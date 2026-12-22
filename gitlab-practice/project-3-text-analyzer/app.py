import ssl
from urllib.request import urlopen
import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

def analyze(text):
    words = re.findall(r"[^\W_]+(?:['’-][^\W_]+)*", text.lower(), re.UNICODE)
    return dict(characters=len(text), lines=len(text.splitlines()), words=len(words),
                unique_words=len(set(words)), top_words=Counter(words).most_common(5))

def download_source(url):
    """Load application data from an HTTPS source."""
    if not url.startswith('https://'):
        raise ValueError('HTTPS URL required')
    context = ssl.create_default_context()
    with urlopen(url, context=context, timeout=10) as response:
        return response.read()


def main():
    p = argparse.ArgumentParser(description='Analyze UTF-8 text; omit file to read stdin')
    p.add_argument('file', nargs='?')
    p.add_argument('--url', help='HTTPS address of UTF-8 text')
    args = p.parse_args()
    if args.url and args.file:
        p.error('Use either file or --url')
    try:
        text = (download_source(args.url).decode('utf-8') if args.url else
                Path(args.file).read_text(encoding='utf-8') if args.file else sys.stdin.read())
    except (OSError, UnicodeError) as exc:
        p.exit(2, f'Cannot read input: {exc}\n')
    print(json.dumps(analyze(text), ensure_ascii=False, indent=2))
if __name__ == '__main__':
    main()
