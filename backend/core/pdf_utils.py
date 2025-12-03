from PyPDF2 import PdfReader

def parse_pdf(pdf_path: str, output_path: str) -> str:
    pdf_reader = PdfReader(pdf_path)

    # Extract text from the PDF
    extracted_text = []
    collecting = True
    # 遍历PDF的每一页，提取文本内容并添加到列表中
    for page in pdf_reader.pages:
        text = page.extract_text()
        if text and collecting:
            # Check for the end condition - stop at "References" or "REFERENCES"
            if "References" in text:
                references_start = text.index("References")
                extracted_text.append(text[:references_start])
                collecting = False  # Stop collecting at References
            elif "REFERENCES" in text:
                references_start = text.index("REFERENCES")
                extracted_text.append(text[:references_start])
                collecting = False  # Stop collecting at REFERENCES
            else:
                extracted_text.append(text)

    # Join all collected text
    final_text = "\n".join(extracted_text)

    # Save to .txt file
    with open(output_path, "w", encoding="utf-8") as file:
        file.write(final_text)

    return output_path


def get_head(pdf_path: str) -> str:
    # Load the PDF file
    pdf_reader = PdfReader(pdf_path)

    # Extract content from the beginning of the PDF until the section "Introduction"
    extracted_text = []
    collecting = True

    for page in pdf_reader.pages:
        text = page.extract_text()
        if text and collecting:
            # Stop collecting once "Introduction" is found
            if "Introduction" in text:
                introduction_index = text.index("Introduction")
                extracted_text.append(
                    text[:introduction_index]
                )  # Only collect content before "Introduction"
                break
            else:
                extracted_text.append(text)

    # Join the collected text and return as a single string
    return "\n".join(extracted_text)
