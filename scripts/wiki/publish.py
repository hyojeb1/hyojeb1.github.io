"""Export a new static folder, without modifying an existing release."""
import argparse
from pathlib import Path
import json
from wiki import Doc,build,read_docs,site_chrome,HERE

def demo():
    return {d.title:d for d in [
        Doc('위키 둘러보기','이용 안내','안내','''이 페이지는 **공개판 예시**입니다. 예시로 쓴 세 문서만 들어 있습니다.

## 문서 찾기
검색창에 ‘목차’를 입력해 보세요. 방향키로 문서를 고르고 Enter로 열 수 있습니다.

## 이어 읽기
[[문서 링크#문단 링크|문단으로 바로 이동]]하거나 [[목차]]를 열어 보세요.'''),
        Doc('문서 링크','웹','개념','''문서 링크를 누르면 다른 글을 읽을 수 있습니다. [[위키 둘러보기]]로 돌아갈 수도 있습니다.

## 문단 링크
긴 글에서는 [[목차]]를 이용해 원하는 부분으로 바로 이동할 수 있습니다.'''),
        Doc('목차','웹','개념','''목차는 글의 제목을 순서대로 보여 줍니다.

## 사용법
읽고 싶은 제목을 누르면 그 문단으로 이동합니다. [[문서 링크]]에서도 같은 방법을 쓸 수 있습니다.''')
    ]}

def export(docs,out,site=None):
    files = build(docs,site=site)
    out.mkdir()
    for name,data in files.items():
        path = out/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--demo',action='store_true')
    group.add_argument('--root',type=Path)
    p.add_argument('--site',type=Path,help='블로그 저장소. 공통 헤더·푸터와 style.css 링크를 넣는다.')
    args = p.parse_args()
    if args.demo:
        docs = demo()
    else:
        approvals = json.loads((HERE/'approved.json').read_text('utf8'))
        if not isinstance(approvals,dict) or not approvals:
            p.error('공개할 문서 버전을 먼저 승인하세요.')
        omit = json.loads((HERE/'omit.json').read_text('utf8'))
        docs = read_docs(args.root,approvals,omit)
    export(docs,args.out,args.site and site_chrome(args.site))
