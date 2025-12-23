#!/usr/bin/env python3
"""
Parallel PDF OCR Extractor using Mistral OCR API
Optimized for Mistral's OCR API
"""

import os
import sys
import base64
import time
from pathlib import Path
from pdf2image import convert_from_path
from mistralai import Mistral
from tqdm import tqdm
from PIL import Image
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor, as_completed


def resize_image_if_needed(image, max_width=1600):
    """Resize image if too large"""
    width, height = image.size
    if width > max_width:
        ratio = max_width / width
        new_height = int(height * ratio)
        return image.resize((max_width, new_height), Image.Resampling.LANCZOS)
    return image


def pdf_to_images(pdf_path, dpi=150):
    """Convert PDF to images"""
    print(f"Converting PDF to images: {Path(pdf_path).name}")
    images = convert_from_path(pdf_path, dpi=dpi)
    print(f"Converted {len(images)} pages")
    return images


def image_to_base64(image, quality=75):
    """Convert image to base64 with compression"""
    image = resize_image_if_needed(image, max_width=1600)
    buffered = BytesIO()
    image.convert('RGB').save(buffered, format="JPEG", quality=quality, optimize=True)
    img_str = base64.b64encode(buffered.getvalue()).decode()
    return img_str


def extract_text_from_image(page_num, image, api_key):
    """Extract text using Mistral OCR API"""
    start_time = time.time()

    try:
        # Initialize Mistral client
        client = Mistral(api_key=api_key)

        # Convert image to base64
        img_base64 = image_to_base64(image)

        # Create data URL for the image
        image_data_url = f"data:image/jpeg;base64,{img_base64}"

        # Call Mistral OCR API
        ocr_response = client.ocr.process(
            model="mistral-ocr-latest",
            document={
                "type": "image_url",
                "image_url": image_data_url
            },
            table_format="markdown"
        )

        # Extract text from response
        # The response contains pages, and we need to get the markdown content
        text_content = ""
        if hasattr(ocr_response, 'pages') and ocr_response.pages:
            for page in ocr_response.pages:
                if hasattr(page, 'markdown'):
                    text_content += page.markdown + "\n"

        elapsed = time.time() - start_time
        return page_num, text_content, elapsed, None

    except Exception as e:
        elapsed = time.time() - start_time
        return page_num, None, elapsed, str(e)


def check_mistral_api():
    """Check if Mistral API key is configured"""
    api_key = os.environ.get("MISTRAL_API_KEY")
    if not api_key:
        return False, "MISTRAL_API_KEY environment variable not set"

    try:
        # Test API connection
        client = Mistral(api_key=api_key)
        return True, "Mistral API key is configured"
    except Exception as e:
        return False, f"Mistral API error: {e}"


def process_pdf_parallel(pdf_path, output_path, api_key=None, dpi=150, max_workers=4):
    """Process PDF with parallel processing using Mistral OCR API"""
    print(f"\n{'='*80}")
    print(f"Processing: {Path(pdf_path).name}")
    print(f"{'='*80}\n")

    # Get API key
    if not api_key:
        api_key = os.environ.get("MISTRAL_API_KEY")
        if not api_key:
            print("✗ Error: MISTRAL_API_KEY not provided or set in environment")
            return

    # Convert PDF to images
    try:
        images = pdf_to_images(pdf_path, dpi=dpi)
    except Exception as e:
        print(f"✗ Error converting PDF: {str(e)}")
        return

    # Initialize output file
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(f"OCR Extraction from: {Path(pdf_path).name}\n")
        f.write(f"Model: Mistral OCR API (mistral-ocr-latest)\n")
        f.write(f"Total Pages: {len(images)}\n")
        f.write(f"Processing mode: Parallel ({max_workers} workers)\n")
        f.write(f"{'='*80}\n\n")

    # Process pages in parallel
    total_start = time.time()
    results = {}

    print(f"Processing {len(images)} pages with {max_workers} parallel workers...")

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_page = {
            executor.submit(extract_text_from_image, i+1, img, api_key): i+1
            for i, img in enumerate(images)
        }

        with tqdm(total=len(images), desc="Processing pages") as pbar:
            for future in as_completed(future_to_page):
                page_num, text, elapsed, error = future.result()
                results[page_num] = (text, elapsed, error)
                pbar.update(1)

                if error:
                    print(f"✗ Page {page_num} failed: {error}")
                else:
                    print(f"✓ Page {page_num} completed in {elapsed:.1f}s")

    # Write results in page order
    print("\nWriting results to file...")
    successful = 0

    for page_num in sorted(results.keys()):
        text, elapsed, error = results[page_num]

        with open(output_path, 'a', encoding='utf-8') as f:
            f.write(f"--- Page {page_num} ---\n\n")

            if error:
                f.write(f"[ERROR: {error}]\n\n")
            else:
                f.write(text)
                successful += 1

            f.write(f"\n{'='*80}\n\n")

    total_time = time.time() - total_start
    avg_time = total_time / len(images) if images else 0

    print(f"\n✓ OCR extraction completed!")
    print(f"✓ Output: {output_path}")
    print(f"✓ Success: {successful}/{len(images)} pages")
    print(f"✓ Total time: {total_time/60:.2f} minutes ({total_time:.0f}s)")
    print(f"✓ Effective time per page: {avg_time:.1f}s")
    print(f"✓ Speedup: ~{max_workers:.1f}x faster than sequential\n")


def process_pdf(pdf_path, output_path, api_key=None, dpi=150, max_workers=4, progress_callback=None):
    """
    Process PDF with parallel processing - API-friendly wrapper

    Args:
        pdf_path: Path to input PDF
        output_path: Path to output text file
        api_key: Mistral API key (if not provided, will use MISTRAL_API_KEY env var)
        dpi: DPI for PDF conversion
        max_workers: Number of parallel workers
        progress_callback: Optional callback function(page_num, total_pages, status)

    Returns:
        dict: Processing results with statistics
    """

    # Get API key
    if not api_key:
        api_key = os.environ.get("MISTRAL_API_KEY")
        if not api_key:
            raise Exception("MISTRAL_API_KEY not provided or set in environment")

    # Convert PDF to images
    try:
        images = pdf_to_images(pdf_path, dpi=dpi)
    except Exception as e:
        raise Exception(f"Error converting PDF: {str(e)}")

    # Initialize output file
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(f"OCR Extraction from: {Path(pdf_path).name}\n")
        f.write(f"Model: Mistral OCR API (mistral-ocr-latest)\n")
        f.write(f"Total Pages: {len(images)}\n")
        f.write(f"Processing mode: Parallel ({max_workers} workers)\n")
        f.write(f"{'='*80}\n\n")

    # Process pages in parallel
    total_start = time.time()
    results = {}

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_page = {
            executor.submit(extract_text_from_image, i+1, img, api_key): i+1
            for i, img in enumerate(images)
        }

        for future in as_completed(future_to_page):
            page_num, text, elapsed, error = future.result()
            results[page_num] = (text, elapsed, error)

            if progress_callback:
                status = "error" if error else "success"
                progress_callback(page_num, len(images), status)

    # Write results in page order and collect page data
    successful = 0
    pages_data = {}  # For JSON output

    for page_num in sorted(results.keys()):
        text, elapsed, error = results[page_num]

        # Collect page data for JSON output
        page_key = f"page_{page_num}"
        if error:
            pages_data[page_key] = {
                "status": "error",
                "error": str(error),
                "text": None,
                "processing_time": elapsed
            }
        else:
            pages_data[page_key] = {
                "status": "success",
                "text": text.strip(),
                "processing_time": elapsed,
                "char_count": len(text)
            }

        # Write to text file
        with open(output_path, 'a', encoding='utf-8') as f:
            f.write(f"--- Page {page_num} ---\n\n")

            if error:
                f.write(f"[ERROR: {error}]\n\n")
            else:
                f.write(text)
                successful += 1

            f.write(f"\n{'='*80}\n\n")

    total_time = time.time() - total_start
    avg_time = total_time / len(images) if images else 0

    return {
        "success": True,
        "total_pages": len(images),
        "successful_pages": successful,
        "total_time": total_time,
        "avg_time_per_page": avg_time,
        "output_file": output_path,
        "pages_data": pages_data  # NEW: Page-by-page OCR data in JSON format
    }


def main():
    """Main function"""

    # Check Mistral API
    api_ok, api_msg = check_mistral_api()
    if not api_ok:
        print(f"✗ {api_msg}")
        print(f"  Please set MISTRAL_API_KEY environment variable")
        print(f"  Example: export MISTRAL_API_KEY='your-api-key-here'")
        sys.exit(1)

    print(f"✓ {api_msg}")
    print("✓ Using Mistral OCR API (mistral-ocr-latest)")

    # PDF files
    pdf_files = [
        "BrightRock - Forrest Gorczany's Cover Proposal - reference 109967710.pdf",
        "BrightRock - Leslie Runolfsdottir's Cover Proposal - reference 123673303.pdf"
    ]

    # Configuration optimized for Mistral OCR API
    dpi = 150
    max_workers = 4  # Parallel processing

    print(f"\n{'='*80}")
    print(f"Parallel PDF OCR using Mistral OCR API")
    print(f"{'='*80}\n")
    print(f"Configuration:")
    print(f"  Model: mistral-ocr-latest")
    print(f"  DPI: {dpi}")
    print(f"  Image size: Max 1600px")
    print(f"  Parallel workers: {max_workers}")
    print(f"  PDFs to process: {len(pdf_files)}")
    print()

    # Process PDFs
    for pdf_file in pdf_files:
        if not os.path.exists(pdf_file):
            print(f"✗ File not found: {pdf_file}")
            continue

        output_file = f"OCR_Mistral_{Path(pdf_file).stem}.txt"

        try:
            process_pdf_parallel(pdf_file, output_file, dpi=dpi, max_workers=max_workers)
        except Exception as e:
            print(f"✗ Error: {str(e)}")
            import traceback
            traceback.print_exc()

    print(f"\n{'='*80}")
    print("All PDFs processed!")
    print(f"{'='*80}\n")


if __name__ == "__main__":
    main()
