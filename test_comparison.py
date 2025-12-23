#!/usr/bin/env python3
"""
Test Script for Policy Comparison API

Tests the /compare-policies endpoint with sample documents and parameters.
"""

import requests
import json
import sys


def test_comparison_api(base_url="http://localhost:8000"):
    """
    Test the policy comparison API
    """

    print("="*70)
    print("TESTING POLICY COMPARISON API")
    print("="*70)
    print()

    # API endpoint
    url = f"{base_url}/compare-policies"

    # Test data
    comparison_request = {
        "document1": "OCR_Ministral_BrightRock - Forrest Gorczany's Cover Proposal - reference 109967710.txt",
        "document2": "OCR_Ministral_BrightRock - Leslie Runolfsdottir's Cover Proposal - reference 123673303.txt",
        "parameters": [
            "Premium (monthly cost)",
            "Total coverage amount",
            "Coverage for permanent disability",
            "Coverage for death",
            "Maximum coverage age",
            "Premium payment options",
            "Accidental cover",
            "Money back benefits",
            "Premium waiver on disability or critical illness"
        ],
        "model_name": "llama3.2:latest"
    }

    print(f"Endpoint: {url}")
    print(f"\nDocument 1: {comparison_request['document1']}")
    print(f"Document 2: {comparison_request['document2']}")
    print(f"\nParameters to compare ({len(comparison_request['parameters'])}):")
    for i, param in enumerate(comparison_request['parameters'], 1):
        print(f"  {i}. {param}")

    print(f"\nUsing LLM model: {comparison_request['model_name']}")
    print("\n" + "="*70)
    print("SENDING REQUEST... (This may take 30-60 seconds)")
    print("="*70)
    print()

    try:
        # Send POST request
        response = requests.post(
            url,
            json=comparison_request,
            timeout=120  # 2 minute timeout for LLM processing
        )

        if response.status_code == 200:
            result = response.json()

            print("✓ SUCCESS!")
            print("="*70)
            print()

            # Print summary
            if "summary" in result:
                print(result["summary"])
            else:
                print("COMPARISON RESULT:")
                print(json.dumps(result, indent=2))

            # Save full result to file
            output_file = "comparison_result.json"
            with open(output_file, 'w') as f:
                json.dumps(result, f, indent=2)

            print(f"\n✓ Full comparison result saved to: {output_file}")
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
        print("The LLM comparison is taking longer than expected.")
        print("This is normal for large documents. Try increasing the timeout.")
        return False

    except requests.exceptions.ConnectionError:
        print(f"✗ ERROR: Could not connect to {base_url}")
        print("Make sure the API server is running:")
        print("  python3 api.py")
        return False

    except Exception as e:
        print(f"✗ ERROR: {str(e)}")
        return False


def test_simple_comparison(base_url="http://localhost:8000"):
    """
    Test with fewer parameters for faster results
    """

    print("="*70)
    print("QUICK TEST - Comparing only 3 parameters")
    print("="*70)
    print()

    url = f"{base_url}/compare-policies"

    # Simplified request
    comparison_request = {
        "document1": "OCR_Ministral_BrightRock - Forrest Gorczany's Cover Proposal - reference 109967710.txt",
        "document2": "OCR_Ministral_BrightRock - Leslie Runolfsdottir's Cover Proposal - reference 123673303.txt",
        "parameters": [
            "Premium (monthly cost)",
            "Total coverage amount",
            "Maximum coverage age"
        ],
        "model_name": "llama3.2:latest"
    }

    print("Comparing 3 key parameters for faster results...")
    print()

    try:
        response = requests.post(url, json=comparison_request, timeout=90)

        if response.status_code == 200:
            result = response.json()
            print("✓ Quick test successful!")
            if "summary" in result:
                print(result["summary"])
            return True
        else:
            print(f"✗ Error: {response.status_code}")
            return False

    except Exception as e:
        print(f"✗ Error: {str(e)}")
        return False


if __name__ == "__main__":
    # Check command line arguments
    if len(sys.argv) > 1:
        if sys.argv[1] == "--quick":
            test_simple_comparison()
        elif sys.argv[1] == "--help":
            print("Usage:")
            print("  python3 test_comparison.py          # Full test")
            print("  python3 test_comparison.py --quick  # Quick test (3 parameters)")
            print("  python3 test_comparison.py --help   # Show this help")
        else:
            print(f"Unknown option: {sys.argv[1]}")
            print("Use --help for usage information")
    else:
        # Run full test
        test_comparison_api()
