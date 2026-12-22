"""讀俐文的 YouTube 播放清單（公開 RSS，不用金鑰），產生 data/videos.json。
新影片：加進 YouTube 播放清單就會出現。標題會自動去掉 #標籤；想自訂標題就寫在 videos_config.json 的 titles。
RSS 每個清單最多給 15 支，清單超過 15 支時，舊影片沿用上一次的 videos.json。
用法：python build_videos.py --out data
"""
import argparse, json, os, re, sys, urllib.request
import xml.etree.ElementTree as ET

NS = {'a': 'http://www.w3.org/2005/Atom', 'yt': 'http://www.youtube.com/xml/schemas/2015'}
HERE = os.path.dirname(os.path.abspath(__file__))
DROP = ('海線買房', '海線賣房', '沙鹿買房', '沙鹿賣房', '房屋買賣', '海線房屋配對', '賴俐文')


def clean(title):
    t = re.split(r'[#＃]', title)[0]
    parts = [p.strip() for p in t.split('｜')]
    return '｜'.join(p for p in parts if p and not any(d in p for d in DROP)) or title.strip()


def fetch(pid):
    url = 'https://www.youtube.com/feeds/videos.xml?playlist_id=' + pid
    with urllib.request.urlopen(url, timeout=30) as r:
        root = ET.fromstring(r.read())
    out = []
    for e in root.findall('a:entry', NS):
        link = e.find("a:link[@rel='alternate']", NS)
        out.append({'id': e.find('yt:videoId', NS).text,
                    'title': e.find('a:title', NS).text or '',
                    'date': e.find('a:published', NS).text[:10],
                    'vertical': '/shorts/' in (link.get('href') if link is not None else '')})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default='data')
    out = ap.parse_args().out
    with open(os.path.join(HERE, 'videos_config.json'), encoding='utf-8') as f:
        cfg = json.load(f)
    path = os.path.join(out, 'videos.json')
    old = []
    if os.path.exists(path):
        with open(path, encoding='utf-8') as f:
            old = json.load(f)['items']
    items = {}
    for pl in cfg['playlists']:
        got = fetch(pl['id'])
        if not got:
            sys.exit('播放清單讀到 0 支，保留舊資料：' + pl['id'])
        for v in got:
            items.setdefault(v['id'], dict(v, title=clean(v['title']), cat=pl['cat']))
        if len(got) >= 15:
            for v in old:
                if v['cat'] == pl['cat']:
                    items.setdefault(v['id'], v)
    for v in cfg['singles']:
        items.setdefault(v['id'], dict(v))
    for i in cfg['hide']:
        items.pop(i, None)
    for i, t in cfg['titles'].items():
        if i in items:
            items[i]['title'] = t
    res = sorted(items.values(), key=lambda v: (v['date'], v['id']), reverse=True)
    os.makedirs(out, exist_ok=True)
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump({'total': len(res), 'items': res}, f, ensure_ascii=False, indent=1)
    print('影片', len(res), '支')


if __name__ == '__main__':
    main()