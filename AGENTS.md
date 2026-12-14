# AGENTS.md

장효제 개인 사이트. 정적 페이지, 빌드 없음. 목적·구조·실행·배포는 `README.md`.

## 작업 방침

- 자유도는 지키고 코드 양은 줄인다. 새 층을 얹기 전에 대체되는 것을 지운다.
- 작업 보고에 추가·삭제 줄 수(`git diff --stat`)를 포함한다.
- 섹션 간 공유는 `style.css` 하나뿐이다. 섹션 전용 스타일·스크립트는 그 폴더 안에 둔다.
- 로컬 절대 경로를 근거로 적지 않는다. 원격 URL과 author로 적고, 로컬 사본은
  작업할 때 찾거나 사람에게 묻는다.

## 배포에서 조용히 빠지는 함정

배포되는 경로는 `scripts/build-site.py`의 `PUBLIC_PATHS`가 정한다. 저장소 루트를
통째로 올리지 않는 이유는 `data/`, `docs/`, `scripts/`, `Playground/`를 공개하지 않기
위해서다. **새 최상위 경로를 만들면 `PUBLIC_PATHS`에 넣어야 한다.** 넣지 않으면
로컬에서는 보이고 배포에서는 사라진다. 반대로 공개 폴더(`works/` 등)에 넣은 파일은
링크가 없어도 전부 공개된다. 초안은 거기 두지 않는다.

## Chess Insights

`chess/`는 Chess.com 공식 PubAPI로 모은 내 Rapid 전적을 집계해 보여주는 단독 페이지다.
상세는 `README.md`.

- `package.json`은 데이터 갱신 스크립트만 담는다. 의존성은 0개고,
  `chess/vendor/chess.js`는 npm이 아니라 저장소에 넣어 둔 원본이다. 수정하지 않는다.
- 새 수치를 문장으로 쓸 때는 추정하지 말고 `npm run update-chess`를 다시 돌려
  검증 출력을 근거로 삼는다. 숫자를 하드코딩하지 않는다.
- Chess.com의 Accuracy / Game Review / Brilliant를 재현했다고 쓰지 않는다. 공개 API가
  준 것만 쓰고, 없는 게임엔 값을 만들지 않는다.

## Travel

`travel/`은 여행 사진첩이다. 상세는 `README.md`.

- `travel/` 아래 HTML·WebP는 `scripts/build-travel.py`의 생성물이다. 손으로 고치지 않는다.
  손으로 쓰는 건 `travel.css`, `lightbox.js`, `route.js`, 원고 `data/travel/*.md`뿐이다.
  `main` push 시 Pages workflow가 빌더와 회귀 검사를 실행하고 생성 HTML을 Pages artifact로 배포한다.
- 선택한 일차 영상·포스터 `travel/<slug>/dayN.mp4`, `covers/dayN.jpg`는 저장소에서 직접 관리한다.
  빌드 스크립트는 이 파일들을 보존하고, 실제 파일이 있는 일차에만 영상을 표시한다.
- 일반 사진은 `travel/<slug>/img/dayN/`, 표지·대표 이미지는 `covers/`에 둔다.
  카톡 공유 시각이나 파일 생성 시점으로 사진의 일차·이벤트 배치를 다시 정하지 않는다.
- 도쿄 여행기의 사진·메모는 잠든 시점을 기준으로 일차를 나눈다. 자정을 넘겨도
  잠들기 전의 사진은 전날 일차에 두며, 사람이 지정한 원고 배치를 따른다.
- Google Takeout 원본 `타임라인.json`과 원본 사진은 로컬에만 둔다. 공개 저장소에는
  필터링된 `data/travel/<slug>-route.json`과 선택 사진 매니페스트
  `data/travel/<slug>-media.json`만 둔다. CI는 이 공개 스냅샷만으로 HTML을 재생성한다.
  로컬 빌드에서 원본 타임라인이 있으면 공개 경로 스냅샷을 갱신한다.
- 도쿄 페이지의 지도는 `semanticSegments.timelinePath`에서 추린 경로만 사용한다.
  위치로 추론한 이벤트 제목은 `지도 추정` 초안으로 표시하고, 사진 EXIF 시각·GPS로 동선을 단정하지 않는다.
- 메모는 원고에 적힌 문장만 쓴다. 여행기·사진 설명을 지어내지 않는다.
- 사진 고르기는 사람이 한다. 일행이 나온 사진의 공개 여부도 사람이 정한다.
- 이벤트 초안의 근거로 여행 단톡방 내보내기를 쓸 수 있다. 저장소에는
  넣지 않고, 인용하지 않는다. 전화번호·계좌·정산 금액이 들어 있다.

## 작업물 문구 (`portfolio/`, `works/`)

**창작 금지.** 근거는 두 곳뿐이다.

- D.O.G: SVN `https://svna.gameinjae.kr/svn/GA7thFinal_RageOfPharaoh`, author `7P_JangHyoje`.
  D.O.G는 Donation, O, Goddess의 약자이고 팀명은 파라오의 분노(RageOfPharaoh)다.
- Aurora Engine: git `https://github.com/khjune6421/AuroraEngine`, author `JANG HYO JE`

로그에 없는 판단·동기·대안은 자리표시자로 남기고 사람에게 묻는다. 추론으로 채운
문장은 어디를 추론했는지 밝힌다. 연락처는 이메일 등 공개 채널만 둔다. 전화번호는
이력서 PDF에만 있다.

## 디자인 규칙

디자인 명세 문서는 두지 않는다. 새 페이지·섹션은 `style.css`의 색·폰트 토큰과 기존
페이지의 톤을 맞춘다. 사람이 말한 것 이상으로 미적 규칙을 지어내지 않는다.
홈(`/`)의 구현 기록은 `docs/home-v1.md`.

- 액센트 `#F1EC95`는 흰 배경 대비가 약 1.2:1이라 흰 바탕에서 글자색으로 쓸 수 없다.
- 접근성 하한: 텍스트 대비 4.5:1 이상, 이미지 `alt` 필수, 포커스 링 유지,
  `prefers-reduced-motion` 존중.

## 폰트

ONE Mobile 3종은 `–`(U+2013)와 `—`(U+2014) 글리프가 비어 있다. cmap에는 있어서 폴백이
걸리지 않고 조용히 빈칸이 된다. 기간은 `~`, 구분은 `·`를 쓴다. 새 기호를 도입할 때는
세 폰트 모두에서 글리프가 비어 있지 않은지 확인한다.

`assets/*.woff2`는 서브셋 산출물이고 원본 OTF는 저장소에 없다. 재생성은:

```
python -m fontTools.subset "<원본>.otf" \
  --unicodes="U+0020-007E,U+00A0-00FF,U+2000-206F,U+20A0-20BF,U+2190-21FF,U+3000-303F,U+1100-11FF,U+3130-318F,U+AC00-D7A3" \
  --flavor=woff2 --output-file="assets/<이름>.woff2"
```
