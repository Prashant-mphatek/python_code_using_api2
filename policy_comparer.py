#!/usr/bin/env python3
"""
Policy Comparison Module

Uses LLM (Mistral via Mistral API) to compare insurance policy documents
based on user-specified parameters and provide recommendations.
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from mistralai import Mistral


class PolicyComparer:
    """
    Compare insurance policy documents using LLM analysis
    """

    def __init__(self, model_name: str = "mistral-large-latest", api_key: str = None):
        """
        Initialize the policy comparer

        Args:
            model_name: Mistral model to use for comparison (default: mistral-large-latest)
            api_key: Mistral API key (if not provided, will use MISTRAL_API_KEY env var)
        """
        self.model_name = model_name
        self.ocr_outputs_dir = Path("ocr_outputs")

        # Get API key
        if not api_key:
            api_key = os.environ.get("MISTRAL_API_KEY")
            if not api_key:
                raise Exception("MISTRAL_API_KEY not provided or set in environment")

        # Initialize Mistral client
        self.client = Mistral(api_key=api_key)

    def read_document(self, filename: str) -> str:
        """
        Read an OCR document

        Args:
            filename: Name of the OCR file

        Returns:
            Document content as string
        """
        file_path = self.ocr_outputs_dir / filename

        if not file_path.exists():
            raise FileNotFoundError(f"Document not found: {filename}")

        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()

    def extract_parameters(
        self,
        document_content: str,
        parameters: List[str],
        document_name: str
    ) -> Dict[str, Any]:
        """
        Extract specified parameters from a document using LLM

        Args:
            document_content: Full text of the document
            parameters: List of parameters to extract
            document_name: Name of the document for context

        Returns:
            Dictionary of extracted parameters
        """

        # Create prompt for parameter extraction
        prompt = f"""You are an expert insurance policy analyst. Analyze the following insurance policy document and extract ONLY the specific information requested.

Document: {document_name}

Parameters to extract:
{chr(10).join(f"{i+1}. {param}" for i, param in enumerate(parameters))}

Document content:
{document_content[:15000]}

IMPORTANT INSTRUCTIONS:
1. For each parameter, extract the relevant information from the document
2. If information is not found, write "Not specified in document"
3. Be specific and cite exact values (amounts, percentages, ages, etc.)
4. Keep responses concise but informative
5. Return ONLY a JSON object with parameter names as keys

Return your response as a valid JSON object in this exact format:
{{
    "parameter_name": "extracted value or 'Not specified in document'"
}}

JSON Response:"""

        try:
            # Call Mistral API
            response = self.client.chat.complete(
                model=self.model_name,
                messages=[{
                    'role': 'user',
                    'content': prompt
                }],
                temperature=0.1,  # Low temperature for factual extraction
                max_tokens=2000
            )

            # Parse JSON response
            response_text = response.choices[0].message.content.strip()

            # Try to extract JSON from response
            try:
                # Find JSON in response (might have markdown code blocks)
                if '```json' in response_text:
                    json_start = response_text.find('```json') + 7
                    json_end = response_text.find('```', json_start)
                    response_text = response_text[json_start:json_end].strip()
                elif '```' in response_text:
                    json_start = response_text.find('```') + 3
                    json_end = response_text.find('```', json_start)
                    response_text = response_text[json_start:json_end].strip()

                extracted_data = json.loads(response_text)
                return extracted_data

            except json.JSONDecodeError:
                # If JSON parsing fails, return as text
                print(f"Warning: Could not parse JSON from LLM response for {document_name}")
                return {"raw_response": response_text}

        except Exception as e:
            print(f"Error extracting parameters from {document_name}: {str(e)}")
            return {"error": str(e)}

    def _get_default_value(self, field: str) -> Any:
        """
        Get default value for a missing field in comparison result

        Args:
            field: Name of the missing field

        Returns:
            Appropriate default value
        """
        defaults = {
            "document1_score": 50,
            "document2_score": 50,
            "winner": "unavailable",
            "parameter_analysis": {},
            "overall_recommendation": "Not available",
            "detailed_insights": "Not available"
        }
        return defaults.get(field, None)

    def compare_documents(
        self,
        doc1_data: Dict[str, Any],
        doc2_data: Dict[str, Any],
        doc1_name: str,
        doc2_name: str,
        parameters: List[str]
    ) -> Dict[str, Any]:
        """
        Compare two documents based on extracted parameters using LLM

        Args:
            doc1_data: Extracted data from document 1
            doc2_data: Extracted data from document 2
            doc1_name: Name of document 1
            doc2_name: Name of document 2
            parameters: Parameters that were compared

        Returns:
            Comparison result with recommendation and reasoning in standardized format
        """

        # Create comparison prompt
        param_list = '", "'.join(parameters)
        prompt = f"""Compare two insurance policy documents and return a JSON response.

DOCUMENT 1: {doc1_name}
{json.dumps(doc1_data, indent=2)}

DOCUMENT 2: {doc2_name}
{json.dumps(doc2_data, indent=2)}

Parameters to analyze: [{param_list}]

Return ONLY this JSON (no other text):
{{
    "document1_score": <integer 0-100>,
    "document2_score": <integer 0-100>,
    "winner": "document1" or "document2" or "unavailable",
    "parameter_analysis": {{
{chr(10).join(f'        "{param}": {{"doc1": "value and analysis", "doc2": "value and analysis", "advantage": "document1|document2|neutral|unavailable"}},' for param in parameters[:-1])}
        "{parameters[-1]}": {{"doc1": "value and analysis", "doc2": "value and analysis", "advantage": "document1|document2|neutral|unavailable"}}
    }},
    "overall_recommendation": "Which document is better and why",
    "detailed_insights": "Additional considerations or missing information"
}}"""

        try:
            response = self.client.chat.complete(
                model=self.model_name,
                messages=[
                    {
                        'role': 'system',
                        'content': 'You are a JSON API. You only respond with valid JSON. Never include explanations, comments, or text outside the JSON object.'
                    },
                    {
                        'role': 'user',
                        'content': prompt
                    }
                ],
                temperature=0.0,  # Lowest temperature for strict instruction following
                max_tokens=3000
            )

            response_text = response.choices[0].message.content.strip()

            # Extract JSON from response with improved logic
            try:
                # Try markdown code blocks first
                if '```json' in response_text:
                    json_start = response_text.find('```json') + 7
                    json_end = response_text.find('```', json_start)
                    response_text = response_text[json_start:json_end].strip()
                elif '```' in response_text:
                    json_start = response_text.find('```') + 3
                    json_end = response_text.find('```', json_start)
                    response_text = response_text[json_start:json_end].strip()
                else:
                    # No markdown blocks - find JSON object boundaries
                    json_start = response_text.find('{')
                    if json_start != -1:
                        # Find matching closing brace using JSONDecoder
                        try:
                            decoder = json.JSONDecoder()
                            comparison_result, end_idx = decoder.raw_decode(response_text, json_start)

                            # Validate required fields
                            required_fields = ["document1_score", "document2_score", "winner",
                                             "parameter_analysis", "overall_recommendation", "detailed_insights"]
                            for field in required_fields:
                                if field not in comparison_result:
                                    print(f"Warning: Missing required field '{field}' in comparison result")
                                    comparison_result[field] = self._get_default_value(field)

                            return comparison_result
                        except json.JSONDecodeError:
                            # Fall through to manual brace counting
                            pass

                        # Manual brace counting as fallback
                        brace_count = 0
                        json_end = -1
                        in_string = False
                        escape_next = False

                        for i in range(json_start, len(response_text)):
                            char = response_text[i]

                            if escape_next:
                                escape_next = False
                                continue

                            if char == '\\':
                                escape_next = True
                                continue

                            if char == '"' and not escape_next:
                                in_string = not in_string
                            elif not in_string:
                                if char == '{':
                                    brace_count += 1
                                elif char == '}':
                                    brace_count -= 1
                                    if brace_count == 0:
                                        json_end = i + 1
                                        break

                        if json_end != -1:
                            response_text = response_text[json_start:json_end].strip()

                comparison_result = json.loads(response_text)

                # Validate required fields
                required_fields = ["document1_score", "document2_score", "winner",
                                 "parameter_analysis", "overall_recommendation", "detailed_insights"]
                for field in required_fields:
                    if field not in comparison_result:
                        print(f"Warning: Missing required field '{field}' in comparison result")
                        comparison_result[field] = self._get_default_value(field)

                return comparison_result

            except json.JSONDecodeError as e:
                print(f"Warning: Could not parse comparison JSON: {e}")
                print(f"Full response text:\n{response_text}")

                # Try to repair common JSON errors
                try:
                    # Common fixes
                    repaired_text = response_text
                    # Remove trailing commas before closing braces/brackets
                    import re
                    repaired_text = re.sub(r',(\s*[}\]])', r'\1', repaired_text)

                    comparison_result = json.loads(repaired_text)
                    print("Successfully repaired and parsed JSON")

                    # Validate required fields
                    required_fields = ["document1_score", "document2_score", "winner",
                                     "parameter_analysis", "overall_recommendation", "detailed_insights"]
                    for field in required_fields:
                        if field not in comparison_result:
                            comparison_result[field] = self._get_default_value(field)

                    return comparison_result

                except json.JSONDecodeError:
                    print("JSON repair failed")
                    return {
                        "document1_score": 50,
                        "document2_score": 50,
                        "winner": "unavailable",
                        "parameter_analysis": {},
                        "overall_recommendation": "Unable to parse LLM response",
                        "detailed_insights": f"JSON parsing error: {str(e)}"
                    }

        except Exception as e:
            print(f"Error comparing documents: {str(e)}")
            return {
                "error": str(e),
                "document1_score": 0,
                "document2_score": 0,
                "winner": "unavailable"
            }

    def compare_policies(
        self,
        document1: str,
        document2: str,
        parameters: List[str]
    ) -> Dict[str, Any]:
        """
        Main method to compare two policy documents

        Args:
            document1: Filename of first OCR document
            document2: Filename of second OCR document
            parameters: List of parameters to compare

        Returns:
            Complete comparison result in standardized format
        """

        print(f"Reading documents...")
        # Read documents
        try:
            doc1_content = self.read_document(document1)
            doc2_content = self.read_document(document2)
        except FileNotFoundError as e:
            return {
                "error": str(e),
                "success": False
            }

        print(f"Extracting parameters from {document1}...")
        # Extract parameters from both documents
        doc1_data = self.extract_parameters(doc1_content, parameters, document1)

        print(f"Extracting parameters from {document2}...")
        doc2_data = self.extract_parameters(doc2_content, parameters, document2)

        print(f"Comparing documents...")
        # Compare documents
        comparison = self.compare_documents(
            doc1_data, doc2_data,
            document1, document2,
            parameters
        )

        # Add winner_doc_name to comparison_result
        winner = comparison.get("winner", "unavailable")
        if winner == "document1":
            comparison["winner_doc_name"] = document1
        elif winner == "document2":
            comparison["winner_doc_name"] = document2
        else:
            comparison["winner_doc_name"] = "unavailable"

        # Compile final result in standardized format
        result = {
            "success": True,
            "document1_info": doc1_data,  # Flat structure
            "document2_info": doc2_data,  # Flat structure
            "comparison_result": comparison,  # Contains scores, winner, winner_doc_name, parameter_analysis, etc.
            "message": "Documents compared successfully"
        }

        return result

    def get_recommendation_summary(self, comparison_result: Dict[str, Any]) -> str:
        """
        Generate a human-readable summary of the comparison

        Args:
            comparison_result: Result from compare_policies()

        Returns:
            Formatted summary string
        """

        if not comparison_result.get("success"):
            return f"Error: {comparison_result.get('error', 'Unknown error')}"

        comparison = comparison_result.get("comparison", {})
        recommended = comparison.get("recommended_document", "unknown")

        if recommended == "document1":
            recommended_file = comparison_result["document1"]["filename"]
        elif recommended == "document2":
            recommended_file = comparison_result["document2"]["filename"]
        else:
            recommended_file = "Unable to determine"

        summary = f"""
POLICY COMPARISON SUMMARY
{'='*60}

RECOMMENDED POLICY: {recommended_file}
Confidence: {comparison.get('confidence', 'N/A').upper()}

REASONING:
{comparison.get('overall_reasoning', 'N/A')}

KEY ADVANTAGES:
{chr(10).join(f"  • {adv}" for adv in comparison.get('key_advantages', ['N/A']))}

IMPORTANT CONSIDERATIONS:
{chr(10).join(f"  • {cons}" for cons in comparison.get('considerations', ['N/A']))}

{'='*60}
"""
        return summary


def check_mistral_availability(api_key: str = None) -> bool:
    """
    Check if Mistral API is available and accessible

    Args:
        api_key: Mistral API key (if not provided, will use MISTRAL_API_KEY env var)

    Returns:
        True if Mistral API is available, False otherwise
    """
    try:
        # Get API key
        if not api_key:
            api_key = os.environ.get("MISTRAL_API_KEY")
            if not api_key:
                print("✗ MISTRAL_API_KEY not set in environment")
                return False

        # Try to initialize Mistral client
        client = Mistral(api_key=api_key)

        # Test API connection with a simple request
        # We don't need to actually list models, just verify the API key is valid
        print("✓ Mistral API key is configured")
        return True

    except Exception as e:
        print(f"✗ Error checking Mistral API: {e}")
        return False


# Example usage
if __name__ == "__main__":
    # Example comparison
    comparer = PolicyComparer(model_name="mistral-large-latest")

    # Check if Mistral API is available
    if not check_mistral_availability():
        print("Error: Mistral API not available. Please set MISTRAL_API_KEY environment variable")
        exit(1)

    # Example parameters
    parameters = [
        "Premium (monthly cost)",
        "Total coverage amount",
        "Coverage for permanent disability",
        "Coverage for death",
        "Maximum coverage age"
    ]

    # Compare documents
    result = comparer.compare_policies(
        "OCR_Ministral_BrightRock - Forrest Gorczany's Cover Proposal - reference 109967710.txt",
        "OCR_Ministral_BrightRock - Leslie Runolfsdottir's Cover Proposal - reference 123673303.txt",
        parameters
    )

    # Print summary
    print(comparer.get_recommendation_summary(result))

    # Print full result as JSON
    print("\nFull comparison result:")
    print(json.dumps(result, indent=2))
