"""Small factual backstop; human review is still required for every CV."""
import re
from tailor.pdf_converter import _strip_tailoring_notes

UNESTABLISHED = ('Python', 'PyTorch', 'TensorFlow', 'LangChain', 'LlamaIndex', 'AWS',
                 'Azure', 'Qdrant', 'Pinecone', 'FAISS', 'Milvus', 'Kubernetes', 'C++',
                 'IELTS', 'TOEFL', 'GPA')


def validate(text: str, source: str) -> None:
    content = _strip_tailoring_notes(text)
    for term in UNESTABLISHED:
        pattern = r'(?<!\w)' + re.escape(term) + r'(?!\w)'
        if re.search(pattern, content, re.I) and not re.search(pattern, source, re.I):
            raise ValueError('CV contains a skill/credential not established in the source: ' + term)
    # Do not allow fabricated quantified results, dates, scores or experience counts.
    def numbers(value):
        return {str(int(n)) for n in re.findall(r'\d+', value)}
    if numbers(content) - numbers(source):
        raise ValueError('CV contains numeric claims not present in the source')
    for percent in re.findall(r'\d+(?:[.,]\d+)?\s*%', content):
        if percent not in source:
            raise ValueError('CV contains an unsupported percentage claim')
    if re.search(r'VNPT\s*AI|VPNT\s*AI', content, re.I):
        raise ValueError('Candidate asked to omit this competition')
