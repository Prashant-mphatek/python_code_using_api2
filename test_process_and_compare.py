#!/usr/bin/env python3
"""
Test Script for Process-and-Compare Endpoint (One-Step Workflow)

Tests the /process-and-compare endpoint that uploads PDFs, processes OCR,
and compares policies in a single API call.
"""

import requests
import json
import sys
from pathlib import Path


def test_process_and_compare(base_url="http://localhost:8000", pdf1=None, pdf2=None):
    """
    Test the process-and-compare endpoint with two PDF files
    """

    print("="*70)
    print("TESTING PROCESS-AND-COMPARE ENDPOINT (One-Step Workflow)")
    print("="*70)
    print()

    # API endpoint
    url = f"{base_url}/process-and-compare"

    # Check if PDF files are provided
    if not pdf1 or not pdf2:
        print("Error: Please provide two PDF file paths")
        print("\nUsage:")
        print("  python3 test_process_and_compare.py <pdf1> <pdf2>")
        print("\nExample:")
        print("  python3 test_process_and_compare.py policy1.pdf policy2.pdf")
        return False

    # Verify files exist
    pdf1_path = Path(pdf1)
    pdf2_path = Path(pdf2)

    if not pdf1_path.exists():
        print(f"Error: File not found: {pdf1}")
        return False

    if not pdf2_path.exists():
        print(f"Error: File not found: {pdf2}")
        return False

    # Comparison parameters
    parameters = [
        "Premium (monthly cost)",
        "Total coverage amount",
        "Maximum coverage age"
    ]

    print(f"Endpoint: {url}")
    print(f"\nPDF 1: {pdf1}")
    print(f"PDF 2: {pdf2}")
    print(f"\nParameters to compare ({len(parameters)}):")
    for i, param in enumerate(parameters, 1):
        print(f"  {i}. {param}")

    print("\n" + "="*70)
    print("UPLOADING AND PROCESSING... (This may take 30-90 seconds)")
    print("="*70)
    print()

    try:
        # Prepare files and data
        files = [
            ('files', (pdf1_path.name, open(pdf1_path, 'rb'), 'application/pdf')),
            ('files', (pdf2_path.name, open(pdf2_path, 'rb'), 'application/pdf'))
        ]

        data = {
            'parameters': json.dumps(parameters),
            'model_name': 'llama3.2:latest'
        }

        # Send POST request
        print("Step 1: Uploading PDFs and processing OCR...")
        print("Step 2: Comparing policies with LLM...")
        print()

        response = requests.post(
            url,
            files=files,
            data=data,
            timeout=180  # 3 minute timeout for OCR + LLM processing
        )

        # Close file handles
        for _, file_tuple in files:
            file_tuple[1].close()

        if response.status_code == 200:
            result = response.json()

            print("✓ SUCCESS!")
            print("="*70)
            print()

            # Print OCR results
            print("OCR PROCESSING RESULTS:")
            print("-"*70)
            for ocr_result in result.get("ocr_results", []):
                print(f"\nFile: {ocr_result['filename']}")
                print(f"  Status: {ocr_result['status']}")
                print(f"  Pages: {ocr_result['successful_pages']}/{ocr_result['total_pages']}")
                print(f"  Time: {ocr_result['total_time']:.2f}s")
                print(f"  Output: {ocr_result['output_file_path']}")

            print("\n" + "="*70)

            # Print comparison summary
            if "summary" in result:
                print(result["summary"])
            else:
                print("COMPARISON RESULT:")
                comparison = result.get("comparison", {})
                print(f"Recommended: {comparison.get('recommended_document', 'N/A')}")
                print(f"Confidence: {comparison.get('confidence', 'N/A')}")
                print(f"\nReasoning:")
                print(comparison.get('overall_reasoning', 'N/A'))

            # Save full result to file
            output_file = "process_and_compare_result.json"
            with open(output_file, 'w') as f:
                json.dump(result, f, indent=2)

            print(f"\n✓ Full result saved to: {output_file}")
            print()

            # Print key details
            comparison = result.get("comparison", {})
            print("="*70)
            print("KEY DETAILS:")
            print("="*70)
            print(f"Recommended Document: {comparison.get('recommended_document', 'N/A')}")
            print(f"Confidence Level: {comparison.get('confidence', 'N/A')}")

            if "key_advantages" in comparison:
                print(f"\nKey Advantages:")
                for adv in comparison["key_advantages"]:
                    print(f"  • {adv}")

            print("="*70)

            return True

        else:
            print(f"✗ ERROR: HTTP {response.status_code}")
            print(f"Response: {response.text}")
            return False

    except requests.exceptions.Timeout:
        print("✗ ERROR: Request timed out")
        print("The OCR + LLM processing is taking longer than expected.")
        print("This is normal for large documents. Try increasing the timeout.")
        return False

    except requests.exceptions.ConnectionError:
        print(f"✗ ERROR: Could not connect to {base_url}")
        print("Make sure the API server is running:")
        print("  python3 api.py")
        return False

    except Exception as e:
        print(f"✗ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    if len(sys.argv) >= 3:
        # Run with provided PDF files
        pdf1 = sys.argv[1]
        pdf2 = sys.argv[2]
        base_url = sys.argv[3] if len(sys.argv) > 3 else "http://localhost:8000"
        test_process_and_compare(base_url, pdf1, pdf2)
    else:
        print("="*70)
        print("PROCESS-AND-COMPARE TEST SCRIPT")
        print("="*70)
        print()
        print("This script tests the one-step workflow that uploads PDFs,")
        print("processes OCR, and compares policies in a single API call.")
        print()
        print("Usage:")
        print("  python3 test_process_and_compare.py <pdf1> <pdf2> [base_url]")
        print()
        print("Examples:")
        print("  # Test locally")
        print("  python3 test_process_and_compare.py policy1.pdf policy2.pdf")
        print()
        print("  # Test on remote server")
        print("  python3 test_process_and_compare.py policy1.pdf policy2.pdf http://65.2.125.223:8000")
        print()
