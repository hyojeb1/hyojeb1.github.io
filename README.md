# hyojeb1.github.io

장효제 개인 사이트. 바닐라 HTML + CSS + ES Module, 사이트 빌드 없음.

독자는 둘이다.

- **나**: `/` 홈에서 기록(여행)과 도구(RSVP)로 간다.
- **채용 담당자**: `/portfolio/`에서 작업물을 고르고 이력서 PDF를 받는다.

`works/<이름>.html`은 작업물 본문이다(기사도 담을 수 있어 works라 부른다).
`/portfolio/`는 works를 고르는 입구이고 본문을 싣지 않는다.

```
index.html     홈 (아래)
home/          홈 전용 CSS·JS
style.css      섹션 간 공유하는 유일한 스타일 (폰트·토큰·공통 헤더·푸터)
portfolio/     작업물 입구
works/         작업물 본문
assets/        폰트, 프로필, 작업물 영상·포스터
travel/        여행 사진첩 (아래). 생성물이지만 커밋한다
tool/          도구 목록 index.html과 도구별 폴더 (아래)
tool/rsvp/     한글 RSVP 속독 리더. 단일 index.html, 의존성 없음
wiki/          개인 위키 공개판. scripts/wiki의 publish.py 생성물
scripts/       travel 빌드·배포 패키징·검사
data/travel/   여행 원고와 공개 스냅샷 (배포되지 않는다)
```

## 실행과 검증

홈은 ES Module을 쓰므로 `file://`로 열지 않는다. 루트에서:

```
python -m http.server 8765 --bind 127.0.0.1
node --test scripts/test_home.mjs         홈 나이트 규칙·BFS·이동 상태
python scripts/check_site.py              패키징 결과의 링크·리소스·공개 범위
python scripts/test_travel_route.py
node scripts/test_route_playback.js
node scripts/check_home_browser.mjs       홈 화면 검사 (로컬 Chrome, 아래)
```

## 배포

`main`에 push하면 `.github/workflows/pages.yml`이 여행 빌드와 위 검사를 실행하고
`scripts/build-site.py`로 `_site/`를 만들어 Pages에 올린다. 공개되는 경로는
`build-site.py`의 `PUBLIC_PATHS`뿐이다. **새 최상위 경로는 거기 추가한다.**
`check_site.py`는 패키징 결과의 최상위가 이 목록과 정확히 같은지 확인한다.

---

## 홈 (`/`)

8×8 평면 보드에서 백 나이트를 L자로 움직여 장소를 고른다. 보드는 DOM 칸 64개다.
나이트 시작 칸과 장소 네 곳(포트폴리오·여행·도구·위키)의 칸은 접속할 때마다 `Date.now()`를 시드로 새로 고른다.
다섯 칸은 서로 겹치지 않는다. 나이트를 움직이지 않아도 헤더 내비와 아래 목적지 카드로 모든 장소에 갈 수 있고,
JS가 없거나 모듈이 실패하면 보드는 숨긴 채 이 링크만 남는다.

```
home/world.js     시드 배치(placeWorld)와 보드 검증. 장소 문구는 없다
home/rules.js     나이트 수, BFS 최단 경로
home/movement.js  이동 상태·경로 큐·취소. DOM에 의존하지 않는다
home/pointer.js   마우스 드래그 앤 드롭, 우클릭 화살표·칸 강조
home/app.js       보드 생성, 선택·이동·자동 이동, 장소 패널
home/home.css     홈 전용 스타일
```

조작:

- 나이트 칸을 눌러 선택하고 점이 찍힌 칸을 누르면 이동한다. 직전 수의 두 칸을 강조한다.
- 마우스: 나이트를 끌어 합법 칸에 놓는다. 우클릭 드래그는 화살표, 우클릭은 칸 강조,
  좌클릭은 둘 다 지운다. 터치는 탭만 쓴다(드래그 없음).
- 보드는 마우스와 터치 전용이다. 보드 칸은 탭 순서에 없고, 키보드로는 헤더·카드 링크를 쓴다.
- 장소 칸을 누르면 설명 패널이 열린다. "나이트로 찾아가기"는 BFS 경로로 자동 이동하고
  "이동 중단"은 현재 착지 후 멈춘다. 페이지 이동은 패널의 링크를 눌렀을 때만 일어난다.
- 움직임 감소 설정에서는 나이트 전환 애니메이션을 끈다.

장소의 제목·설명·URL은 `index.html`의 목적지 카드(`.destination-card`의 `h3`·`p`·`href`)
한 곳에만 둔다. 보드 이름표와 장소 패널은 `app.js`가 이 카드에서 읽는다. 장소 추가는 카드와
헤더 내비에 링크를 넣는 것으로 끝난다. 칸은 `placeWorld(seed)`가 고른다. 같은 시드는 같은 배치를 낸다.
`?seed=<수>`로 배치를 고정할 수 있다. 브라우저 검사는 b1·e3·c6·d2를 내는 시드 `53865481`을 쓴다.

`scripts/check_home_browser.mjs`는 설치된 Chrome을 임시 프로필·headless로 띄워 화면 조작
시나리오 14개를 검사한다. CI에서는 돌지 않는다. 서버를 먼저 띄우고 실행하며, 주소와
Chrome 경로는 `HYOJE_TEST_URL`, `HYOJE_CHROME`으로 바꾼다. 스크린샷과 결과 JSON은
`Playground/verification/`에 쓴다(배포·커밋 제외).

## 도구 (`/tool/`)

`tool/index.html`은 도구 카드 목록이고 홈의 목적지 카드 CSS(`home/home.css`)를 재사용한다.
새 도구는 `tool/<이름>/` 폴더에 페이지를 두고 `tool/index.html`에 카드 하나를 더한다.
`tool/`이 이미 공개 경로라 `PUBLIC_PATHS`는 고치지 않는다.

---

## Travel (`/travel/`)

여행 사진첩. 한 여행이 한 페이지(`/travel/<slug>/`)이고 일차별로 메모와 사진이 있다.
도쿄 페이지는 날짜를 선택해 지도 동선을 재생하고 해당 날짜의 이벤트 초안을 본다.
`style.css`의 폰트·토큰·헤더를 쓰고, `travel/travel.css`가 색 토큰을 다크로 바꾼다.

```
data/travel/<slug>.md      원고. 파일 이름이 URL
scripts/build-travel.py    원고 + 원본 사진 → travel/
travel/travel.css          손으로 쓴다
travel/lightbox.js         손으로 쓴다
travel/route.js            지도 동선 재생. 손으로 쓴다
travel/index.html          생성 (여행 목록)
travel/<slug>/             생성 index.html; 일차 영상은 dayN.mp4로 직접 보관
travel/<slug>/img/dayN/    일차별 사진. 현재 원고의 일차 배치를 따른다
travel/<slug>/covers/      표지·대표 이미지와 영상 포스터 dayN.jpg
travel/<slug>/video/dayN/  이벤트에 붙이는 MP4와 같은 이름의 JPG 포스터
```

원본 사진과 기기의 Google 지도 타임라인 내보내기 JSON은 저장소에 넣지 않는다. 원고 머리말의
`photos:`와 `timeline:`은 로컬 파일을 가리킨다. 지도형 여행은 저장소에 공개 가능한
`route:` 스냅샷과 `media:` 선택 사진 매니페스트를 함께 둔다. 로컬 원본이 있으면 이를
갱신하고, GitHub Actions처럼 원본이 없는 환경에서는 공개 스냅샷만으로 HTML을 다시 만든다.

### 원고 형식

```
---
title: 2026 도쿄
start: 2026-09-17
end: 2026-09-22
photos: <로컬 사진 폴더>
timeline: <로컬 사진 폴더>/타임라인.json
route: data/travel/2026-tokyo-route.json
media: data/travel/2026-tokyo-media.json
photo_count: 829
---

## 1일차_0917          ← photos 아래 폴더 이름과 같아야 한다

메모. 줄바꿈은 그대로 줄바꿈, 빈 줄은 문단.
<https://...>           링크 (도메인 ↗ 로 보인다). [글자](https://...) 도 된다
![사진 설명](KakaoTalk_...jpg)   그 사진에만 설명이 붙는다 (선택)
### 13:50 (확인 전 이벤트 제목)

#### 게임 이름
이벤트 본문 안의 소제목과 메모. 소제목은 시각·지도 핀을 추가하지 않는다.

@stop 1 35.69803,139.77188 아미아미 아키하바라 라디오회관점
이 이벤트 안에서 순서대로 방문한 장소의 메모. 지도에는 1번 숫자 핀으로 표시된다.
```

### 빌드

**하루는 새벽 6시에 바뀐다.** `timeline:`이 있는 도쿄 페이지는 기기에서 내보낸 타임라인의
`semanticSegments.timelinePath`만 사용해 날짜별 경로를 만든다. 한국 쪽은 인천공항
기록만 싣고 집 근처 위치는 제외한다. 비행 중 위치와 `rawSignals`도 싣지 않으며,
기록이 끊긴 구간도 시간순 좌표 사이를 직선으로 잇는다. 이는 실제 이동 경로가 아니라
발자취를 되짚기 위한 연결선이다. 재생 중 지도는 현재 위치를 따라가고,
주변 좌표의 이동 폭에 맞춰 장거리에서는 줌아웃, 한 장소 주변에서는 줌인한다.
지도는 MapLibre GL JS와 OpenFreeMap 벡터 지도를 사용하므로 화면 표시에는 인터넷 연결이 필요하다.
괄호로 감싼 이벤트 제목은 확인 전 초안이고, `지도 추정` 표시는 위치 기록에서 추론한 제목이다.
카톡으로 공유받은 사진의 EXIF 시각·GPS는 지도 동선이나 이벤트 분류에 쓰지 않는다.

각 일차 폴더 안에 `pick/`을 만들고 쓸 사진을 복사한다. 도쿄 페이지에서는 폴더의 일차에
붙고 파일명 순서로 나온다. 다른 여행에서 `timeline:`이 없으면 기존의 사진 시각 띠를 쓴다.

도쿄 페이지의 특정 이벤트에 사진을 붙이려면 그 이벤트 본문에
`![설명](./img/dayN/<원본 파일명에서 확장자를 뺀 이름>.webp)`를 적는다. 빌더가 해당 일차
폴더의 선택된 원본을 WebP로 변환하고, CI에서는 저장소에 있는 WebP를 사용한다.
해당 일차 폴더에 없으면 다른 일차 폴더에서 같은 파일명 원본을 찾는다. 중복된 원본은
오류로 알리고, 사진이 붙을 일차·이벤트는 원고의 지정대로 유지한다.
카톡 공유 시각이나 파일 생성 시점으로 일차를 다시 분류하지 않는다. 공유 사진도 같은
일차 폴더에 두고, 별도 분류 폴더는 표지·대표 이미지를 위한 `covers/`다.
도쿄 여행기의 사진·메모는 수면을 기준으로 일차를 나눈다. 자정 이후라도 잠들기 전의
사진은 전날 일차에 붙인다. 사진 갤러리는 한 줄 최대 3장이고, 4장은 2+2로 배치한다.
특정 이벤트의 행별 사진 수를 바꾸려면 본문에 `@gallery 2+2+1`을 적는다. 사진 순서는
원고를 따르며, 지정한 행별 수의 합이 사진 수와 다르면 빌드를 중단한다.
머리말의 `day2_event_start: 0`은 2일차 본문과 지도 이벤트 번호를 0부터 표시한다.

이벤트 영상은 `![설명](./video/dayN/<이름>.mp4)`로 붙인다. 웹 재생용 H.264/AAC MP4와
같은 이름의 JPG 포스터를 저장소에서 관리한다. 빌더는 두 파일의 존재를 확인하고
해당 이벤트에 재생 버튼이 있는 영상을 표시한다. 자동 재생하지 않는다.

YouTube 링크를 `[영상 제목](https://www.youtube.com/watch?v=...)`처럼 한 줄에 하나씩
적으면 썸네일·제목이 있는 링크 카드로 표시한다. 본문 문장 안의 링크는 그대로 둔다.
썸네일은 `python scripts/build-travel.py --refresh-previews --public-assets`로 받아
`travel/<slug>/previews/youtube/`의 WebP로 저장한다. 저장한 썸네일도 함께 커밋한다.
일반 빌드와 CI는 외부 요청 없이 이 파일을 사용하므로 로컬에서도 같은 미리보기가 나온다.
썸네일이 없는 영상은 제목과 영상 링크를 유지한다. 유튜브 플레이어는 삽입하지 않는다.
미리보기는 한 줄 2개이며, 영상이 하나여도 화면 절반 너비로 표시한다.
`![설명](./previews/이름.webp)`는 참고 이미지를 본문 소제목 아래에 표시한다.
이미지 출처 링크도 원고에 함께 적는다. 이 이미지는 여행 사진 갤러리에 합치지 않는다.
`--public-assets`는 로컬 원본 사진·타임라인 대신 저장소의 공개 스냅샷을 사용한다.

얼굴 스티커는 머리말 `faces: data/travel/<slug>-faces.json`에 연결한다. 원본 파일명별로
방향을 바로잡은 사진 크기(`size`), 사람이 지정한 원의 중심(`center`)·반지름(`radius`),
가릴지 여부(`cover`)를 기록한다. 얼굴의 신원을 자동 판별하지 않는다. 본인 얼굴 공개
여부는 사진마다 사람이 선택한다. 연노랑 원형 스마일 스티커를 원본 수정 없이 WebP와
썸네일에 함께 적용한다. 설정이 있는 사진은 로컬 빌드마다 재생성하고, CI에서는 이미
처리한 공개 WebP를 쓴다. 전부 공개로 바꾸더라도 설정을 지우지 않고 `cover: false`로
바꿔야 기존 스티커가 새 결과물에서 제거된다.
지도형 여행 페이지에서는 `### 시각 미상 제목`도 쓸 수 있다. 이 이벤트는 원고에 적힌
순서를 유지하며, 지도 위치는 `@loc`으로 지정한다. 시각으로 위치를 추정하지 않는다.

```
npm run build-travel                       (= python scripts/build-travel.py)
```

지도 경로는 기기에서 내보낸 Google 지도 타임라인의 위치 기록으로 만들고 명백한 단일 좌표 오차를 제거한다.
지명은 한글 이름이 제공되면 한글로, 없으면 원래 이름으로 표시한다. 방문 장소와 메모는 공개 전 사람이 확인한다.
필요: Python 3 + Pillow.

`main`에 push하면 Pages workflow가 Python/Pillow를 준비하고 `build-travel.py`와
회귀 검사를 실행한 뒤 생성된 여행 HTML을 Pages artifact로 바로 배포한다. CI는 생성물을
별도 커밋하지 않으므로 여러 push가 겹쳐도 빌드 커밋 충돌이 나지 않는다.

스크립트가 하는 일: EXIF 방향 적용 → EXIF·XMP 전부 제거(GPS 포함, 출력에서 다시
검사하고 남아 있으면 멈춘다) → 긴 변 1200px 썸네일과 2400px 확대본 WebP. ICC 색
프로필만 남긴다. 원본보다 새 WebP가 있으면 다시 만들지 않고, 쓰이지 않는 WebP는 지운다.

도쿄 여행의 영상과 포스터는 `travel/2026-tokyo/dayN.mp4`, `covers/dayN.jpg`에
저장소 파일로 보관한다. 현재는 5일차만 있다. 원고의 `cover_day: 5`는 여행 목록 카드의
영상과 상세 헤더의 이미지를 고른다. 상세 페이지에서는 해당 일차를 선택했을 때 그날
영상이 보인다. 빌드 스크립트는 이 파일들을 삭제하지 않는다. GitHub는 100MB 넘는 파일을 받지 않는다.
