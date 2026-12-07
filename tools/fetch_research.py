# -*- coding: utf-8 -*-
"""Download selected files from the research repo via the GitHub API (base64 blobs)."""
import base64
import io
import json
import os
import urllib.request

REPO = 'Lazusion/persona2-innocent-sin-cn-hanization-ai-research'
OUT = r'D:\ds工作区\persona2-research'

FILES = {
    'README.md': '2117dc91850e2e231a76ec431e903aa98dc4fd12',
    'SUMMARY.md': 'e3f74a9a8794a2a4b1aeea1ee77d6c04b332213b',
    'JOURNEY.md': '47323693dd7a04584c50376913340bf8aaac4bff',
    'reference/syscg-format.md': '089bb4fb08e37eba054a83858862c344d0696585',
    'reference/font-expansion.md': '2f255d0283896fb8c6a8d8b556ea3f918a8b469f',
    'reference/cpk-format.md': 'b5a8d92fda002d40d4f1886cda2dc426433bc1e8',
    'reference/cpk-repacking.md': 'dcd1606e4dfe23f3186ebe2e93f241cbcc8922d9',
    'reference/script-format.md': '00c87ae5d29f267fa9bb3d21c42e133809a8bf2c',
    'reference/french-tool.md': '63ec53490d7db681b72a796a436c1744339b11fb',
    'data/font_charset.txt': 'eaabafc9023d34931996b8af6625b977cfa774f6',
    'data/cn_code_map.txt': 'f497fa356524cd9a4f2e31cafc043f9da8f522c8',
    'tools/map_font_layout.py': 'be31351aca36a88bf6b4565c485b4cf1f1959162',
    'tools/analyze_syscg.py': '6c7155217f646fb7d5b8dcf6019270d9b6d4ed5d',
    'tools/render_glyphs.py': '455b9897f63cdec1e6ce56a6e9826567f5426cec',
    'tools/crilayla.py': '526f8efdcb46efbafa59875100a9e004353c3eda',
    'tools/cpk_repack.py': 'd2c66c0204f1a4cece9e02eae2e4105a32e4e403',
    'tools/p2is_tool.py': '04742b54daf6305cdc1a8f3e32c4352f3090017f',
    'tools/expand_font_v4.py': '716b6d64aa1a857b6f347bb08c6c158eee2e0cb5',
    'tools/build_cn_font.py': 'c2b91ea94485ea73391358c2e3813776c6634f7f',
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, sha in FILES.items():
        url = 'https://api.github.com/repos/%s/git/blobs/%s' % (REPO, sha)
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'dsh'})
            data = json.load(urllib.request.urlopen(req, timeout=30))
            content = base64.b64decode(data['content'])
            path = os.path.join(OUT, name.replace('/', os.sep))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with io.open(path, 'wb') as f:
                f.write(content)
            print('%-34s %6d bytes' % (name, len(content)))
        except Exception as e:
            print('%-34s FAIL %s' % (name, e))


if __name__ == '__main__':
    main()
