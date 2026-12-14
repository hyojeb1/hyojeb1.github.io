# 혼합형 위키

이 폴더는 블로그 저장소에 커밋하지만 배포하지 않는다(`scripts/`는 `PUBLIC_PATHS` 밖). node_modules, Mistune wheel, release, preview는 `.gitignore`로 뺀다. 원본 위키의 파일을 수정하지 않는다.

## 열기

- 개인판은 `private.cmd`를 더블클릭한다. 터미널의 일회용 코드를 열린 브라우저에 붙여 넣고 로그인한다. 로그아웃하면 터미널에 새 코드가 나온다.
- 공개판 예시는 `demo.cmd`를 더블클릭한다. 예시 문서 3개만 사용한다.
- 터미널에서 Ctrl+C로 종료한다. 원문을 새로 읽으려면 다시 실행한다.

개인판은 이 PC의 127.0.0.1에서만 실행한다. 로그인 코드를 다른 사람에게 보내지 않는다. 같은 PC의 다른 사용자를 위한 계정 관리나 인터넷 접속은 지원하지 않는다. 원본 자료와 첨부는 제공하지 않는다. 페이지와 검색 색인은 메모리에서 생성한다. 브라우저 방문 기록에는 주소와 제목이 남을 수 있다.

## 공개 절차

1. 사용자가 문서의 제목, 분류, 수집일, 본문, 외부 인용과 출처, 링크를 검토한다. 원문 변경이 필요하면 위키 담당자에게 요청한다.
2. 승인한 버전만 approved.json에 넣는다. 키는 확장자를 제외한 문서 이름이고 값은 원본 파일 바이트의 SHA-256 소문자 64자리다. 용어는 키를 `용어집#표제어`로 쓰고, wiki.glossary가 반환하는 해당 항목 본문의 UTF-8 바이트를 해시한다. 확인 대기 용어는 먼저 검토한다.
3. `python -B publish.py release --root "<위키 저장소>" --site ../..`로 새 폴더를 만든다. `--site`는 블로그의 공통 헤더·푸터와 style.css 링크를 넣는다. 기존 출력에는 덮어쓰지 않는다. 미공개 문서·표제어로 가는 위키링크는 글자만 남긴다. 누락된 문단과 버전 변경은 생성을 중단한다. 공개판에서 뺄 줄은 omit.json에 문서별로 원문 그대로 적는다. 승인 해시는 원본 기준이고, 적은 줄이 원문에 정확히 한 번 없으면 생성을 중단한다. 코드 예시와 일반 텍스트 속 개인 정보는 사람이 별도로 확인한다.
4. HTML, 주소, 역링크, 검색 색인을 검토한 뒤 승인된 출력 폴더 내용만 별도 GitHub Pages 저장소에 올린다. 이 작업 폴더, 승인 목록, 위키 저장소는 올리지 않는다. 현재 외부 배포는 연결하지 않았다.

## 실행 환경과 검증

Python 3.14, PyYAML, Mistune 3.4.0을 사용한다. 실행 폴더의 Mistune wheel을 직접 읽는다. 새 환경에서는 다음 명령으로 준비한다.

```
python -m pip install PyYAML
python -m pip download mistune==3.4.0
python -X utf8 -B test_wiki.py "<위키 저장소>"
```

Chrome 검사는 Node.js와 playwright-core를 사용한다. preview가 없을 때만 `python -B publish.py preview --demo`로 예시를 생성한다.

```
npm.cmd install --prefix . --no-save --ignore-scripts playwright-core
python -X utf8 -B browser.py "<위키 저장소>"
```
