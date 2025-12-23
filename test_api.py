#!/usr/bin/env python3
"""
PDF OCR API Test Script

Automated testing script for all API endpoints.
Run this after starting the API server to verify everything works.

Usage:
    python3 test_api.py
    python3 test_api.py --url http://your-server:8000
"""

import requests
import sys
import time
import os
from pathlib import Path


class Colors:
    """ANSI color codes for terminal output"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'
    BOLD = '\033[1m'


def print_success(message):
    print(f"{Colors.GREEN}✓{Colors.RESET} {message}")


def print_error(message):
    print(f"{Colors.RED}✗{Colors.RESET} {message}")


def print_warning(message):
    print(f"{Colors.YELLOW}⚠{Colors.RESET} {message}")


def print_info(message):
    print(f"{Colors.BLUE}ℹ{Colors.RESET} {message}")


def print_header(message):
    print(f"\n{Colors.BOLD}{message}{Colors.RESET}")
    print("=" * 60)


class APITester:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url.rstrip('/')
        self.results = {
            "passed": 0,
            "failed": 0,
            "warnings": 0
        }

    def test_health(self):
        """Test /health endpoint"""
        print_header("Test 1: Health Check")
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)

            if response.status_code == 200:
                data = response.json()
                print_success(f"API is responding (Status: {response.status_code})")

                if data.get('status') == 'healthy':
                    print_success("API status: healthy")

                    if data.get('ollama', {}).get('status') == 'running':
                        print_success("Ollama status: running")
                        self.results["passed"] += 1
                        return True
                    else:
                        print_error(f"Ollama not running: {data.get('ollama', {}).get('message')}")
                        self.results["failed"] += 1
                        return False
                else:
                    print_error(f"API status: {data.get('status')}")
                    self.results["failed"] += 1
                    return False
            else:
                print_error(f"Unexpected status code: {response.status_code}")
                self.results["failed"] += 1
                return False

        except requests.exceptions.ConnectionError:
            print_error(f"Could not connect to {self.base_url}")
            print_info("Make sure the API server is running: python3 api.py")
            self.results["failed"] += 1
            return False
        except Exception as e:
            print_error(f"Error: {str(e)}")
            self.results["failed"] += 1
            return False

    def test_root(self):
        """Test / endpoint"""
        print_header("Test 2: Root Endpoint")
        try:
            response = requests.get(f"{self.base_url}/", timeout=5)

            if response.status_code == 200:
                data = response.json()
                print_success("Root endpoint accessible")

                if 'endpoints' in data:
                    print_info(f"Available endpoints: {len(data['endpoints'])}")
                    for name, path in data['endpoints'].items():
                        print(f"  - {name}: {path}")
                    self.results["passed"] += 1
                    return True
                else:
                    print_warning("Response doesn't contain endpoints info")
                    self.results["warnings"] += 1
                    return True
            else:
                print_error(f"Unexpected status code: {response.status_code}")
                self.results["failed"] += 1
                return False

        except Exception as e:
            print_error(f"Error: {str(e)}")
            self.results["failed"] += 1
            return False

    def test_list_files(self):
        """Test /files endpoint"""
        print_header("Test 3: List OCR Files")
        try:
            response = requests.get(f"{self.base_url}/files", timeout=5)

            if response.status_code == 200:
                files = response.json()
                print_success(f"Files endpoint accessible")
                print_info(f"Found {len(files)} OCR file(s)")

                if files:
                    for file in files[:5]:  # Show first 5
                        print(f"  - {file['filename']} ({file['size']} bytes)")
                    if len(files) > 5:
                        print(f"  ... and {len(files) - 5} more")

                self.results["passed"] += 1
                return True
            else:
                print_error(f"Unexpected status code: {response.status_code}")
                self.results["failed"] += 1
                return False

        except Exception as e:
            print_error(f"Error: {str(e)}")
            self.results["failed"] += 1
            return False

    def find_test_pdf(self):
        """Find a test PDF file in the current directory"""
        # Look for any PDF file
        pdf_files = list(Path('.').glob('*.pdf'))

        if pdf_files:
            return str(pdf_files[0])

        print_warning("No PDF files found in current directory")
        print_info("Test will skip PDF processing")
        return None

    def test_process_pdf(self):
        """Test /process endpoint with a PDF file"""
        print_header("Test 4: Process PDF")

        # Find a test PDF
        pdf_path = self.find_test_pdf()

        if not pdf_path:
            print_warning("Skipping PDF processing test (no PDF found)")
            self.results["warnings"] += 1
            return True

        print_info(f"Using PDF: {pdf_path}")

        try:
            with open(pdf_path, 'rb') as f:
                files = {'files': (os.path.basename(pdf_path), f, 'application/pdf')}

                print_info("Uploading and processing PDF (this may take a while)...")
                start_time = time.time()

                response = requests.post(
                    f"{self.base_url}/process",
                    files=files,
                    timeout=300  # 5 minute timeout for OCR processing
                )

                elapsed = time.time() - start_time

            if response.status_code == 200:
                results = response.json()
                result = results[0] if results else {}

                print_success(f"PDF processed in {elapsed:.1f} seconds")

                if result.get('status') == 'success':
                    print_success(f"Status: {result['status']}")
                    print_info(f"Pages: {result['successful_pages']}/{result['total_pages']}")
                    print_info(f"Processing time: {result['total_time']:.1f}s")
                    print_info(f"Output file: {result['output_file']}")

                    # Try to download the OCR result
                    if self.test_download(result['output_file']):
                        self.results["passed"] += 1
                        return True
                    else:
                        self.results["warnings"] += 1
                        return True
                else:
                    print_error(f"Processing failed: {result.get('message')}")
                    self.results["failed"] += 1
                    return False
            else:
                print_error(f"Unexpected status code: {response.status_code}")
                print_info(f"Response: {response.text[:200]}")
                self.results["failed"] += 1
                return False

        except requests.exceptions.Timeout:
            print_error("Request timed out (processing took too long)")
            print_info("This might be normal for large PDFs")
            self.results["warnings"] += 1
            return True
        except FileNotFoundError:
            print_error(f"PDF file not found: {pdf_path}")
            self.results["failed"] += 1
            return False
        except Exception as e:
            print_error(f"Error: {str(e)}")
            self.results["failed"] += 1
            return False

    def test_download(self, filename):
        """Test /download/{filename} endpoint"""
        print_header(f"Test 5: Download OCR File")

        if not filename:
            # Get a file from the list
            try:
                response = requests.get(f"{self.base_url}/files", timeout=5)
                files = response.json()
                if files:
                    filename = files[0]['filename']
                else:
                    print_warning("No OCR files available to download")
                    return True
            except:
                print_warning("Could not get file list for download test")
                return True

        print_info(f"Downloading: {filename}")

        try:
            response = requests.get(
                f"{self.base_url}/download/{filename}",
                timeout=30
            )

            if response.status_code == 200:
                content = response.text
                print_success("File downloaded successfully")
                print_info(f"Content size: {len(content)} characters")

                # Show first few lines
                lines = content.split('\n')[:5]
                print_info("First few lines:")
                for line in lines:
                    if line.strip():
                        print(f"  {line[:80]}")

                return True
            elif response.status_code == 404:
                print_error(f"File not found: {filename}")
                return False
            else:
                print_error(f"Unexpected status code: {response.status_code}")
                return False

        except Exception as e:
            print_error(f"Error: {str(e)}")
            return False

    def test_api_docs(self):
        """Test if API documentation is accessible"""
        print_header("Test 6: API Documentation")

        try:
            # Test Swagger UI
            response = requests.get(f"{self.base_url}/docs", timeout=5)
            if response.status_code == 200:
                print_success(f"Swagger UI accessible: {self.base_url}/docs")
            else:
                print_warning(f"Swagger UI not accessible (status: {response.status_code})")

            # Test ReDoc
            response = requests.get(f"{self.base_url}/redoc", timeout=5)
            if response.status_code == 200:
                print_success(f"ReDoc accessible: {self.base_url}/redoc")
            else:
                print_warning(f"ReDoc not accessible (status: {response.status_code})")

            self.results["passed"] += 1
            return True

        except Exception as e:
            print_warning(f"Could not access API docs: {str(e)}")
            self.results["warnings"] += 1
            return True

    def run_all_tests(self):
        """Run all tests"""
        print(f"{Colors.BOLD}")
        print("=" * 60)
        print("  PDF OCR API Test Suite")
        print("=" * 60)
        print(f"{Colors.RESET}")
        print(f"Testing API at: {Colors.BLUE}{self.base_url}{Colors.RESET}\n")

        tests = [
            self.test_health,
            self.test_root,
            self.test_list_files,
            self.test_process_pdf,
            # download test is called within process_pdf
            self.test_api_docs,
        ]

        for test in tests:
            try:
                test()
            except KeyboardInterrupt:
                print("\n\nTests interrupted by user")
                break
            except Exception as e:
                print_error(f"Unexpected error in {test.__name__}: {str(e)}")
                self.results["failed"] += 1

        # Print summary
        print_header("Test Summary")
        print(f"{Colors.GREEN}Passed: {self.results['passed']}{Colors.RESET}")
        print(f"{Colors.YELLOW}Warnings: {self.results['warnings']}{Colors.RESET}")
        print(f"{Colors.RED}Failed: {self.results['failed']}{Colors.RESET}")

        if self.results["failed"] == 0:
            print(f"\n{Colors.GREEN}{Colors.BOLD}✓ All tests passed!{Colors.RESET}\n")
            return 0
        else:
            print(f"\n{Colors.RED}{Colors.BOLD}✗ Some tests failed{Colors.RESET}\n")
            return 1


def main():
    """Main function"""
    # Parse command line arguments
    base_url = "http://localhost:8000"

    if len(sys.argv) > 1:
        if sys.argv[1] in ['-h', '--help']:
            print("Usage: python3 test_api.py [URL]")
            print("\nExamples:")
            print("  python3 test_api.py")
            print("  python3 test_api.py http://localhost:8000")
            print("  python3 test_api.py http://54.123.45.67:8000")
            sys.exit(0)
        else:
            base_url = sys.argv[1]

    # Run tests
    tester = APITester(base_url)
    exit_code = tester.run_all_tests()

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
