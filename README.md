# 🍱 오늘의 식단 — 수원 사내식당 메뉴 픽

수원 사내식당 10곳(R5 B1F · R5 B2F · R5 5F · R3 하모니 · R3 쿠디 · 패밀리홀 · 투게더홀 · R4 오아시스 · R4 레인보우 · R4 밀키웨이)의
중식 식단과 테이크아웃 메뉴를 보고, 별점(★1~5)으로 오늘 먹을 메뉴와 이번 달 픽을 정하는 앱입니다.

| 무엇 | 주소 |
| --- | --- |
| 웹앱 (PWA) | https://lalakate7440-hash.github.io/planeat-menu/ |
| 안드로이드 APK (최신) | https://github.com/lalakate7440-hash/planeat-menu/releases/latest/download/PlanEAT-Menu.apk |
| APK 빌드 기록 (Actions) | https://github.com/lalakate7440-hash/planeat-menu/actions/workflows/build-apk.yml |

APK 파일 이름(`PlanEAT-Menu.apk`)은 예전에 공유된 다운로드 링크를 그대로 쓰기 위해 남겨 둡니다. 앱 안에서 보이는 이름·아이콘은 `오늘의 식단` 입니다.

## 쓰는 법

- **식당 선택** — 맨 위 가로 버튼에서 오늘 갈 식당을 고릅니다. (기본 R5 B1F)
- **별점** — 메뉴 옆 ★ 5개를 눌러 점수를 매깁니다. 같은 별을 한 번 더 누르면 지워집니다.
  - 일반식은 대표 메뉴에, 테이크아웃은 낱개 품목마다 별점을 매길 수 있습니다.
- **내 픽** — `이날 이거 먹기` 를 누르면 그 날짜의 픽으로 저장됩니다.
- **추천** — ★4점 이상을 준 메뉴가 편성되면 위에 추천 배너가 뜨고 카드 테두리가 초록으로 바뀝니다.
- **★5 최애 알림** — ★5를 준 메뉴는 **오늘 전체 식당**을 기준으로 금색 띠에 `식당 라벨 · 메뉴` 칩으로 뜹니다. 식당이나 식사 구분(전체/일반식/테이크아웃)을 바꿔도 같은 자리(식사 구분 바로 아래)에 그대로 남아 있고, 다른 식당 메뉴 칩을 누르면 그 식당으로 옮겨 가 해당 카드로 데려다 줍니다. 메뉴가 7개 이상이면 `외 N개 더 보기`로 펼칩니다.
- **월간 미리 픽 / 내 별점 사전** — 탭에서 이번 달 픽 현황과 내가 매긴 별점 목록을 봅니다.
- 별점과 픽은 **내 기기 브라우저(localStorage)** 에만 저장됩니다. 서버로 보내지 않으며, 기기·브라우저가 다르면 따로 관리됩니다.

## 구성

```
docs/                    GitHub Pages 로 배포되는 웹앱
  index.html             앱 화면·로직 (데이터는 data.json 을 fetch)
  data.json              식단 데이터 (주 1회 자동 갱신)
  manifest.json, icon-*  PWA 매니페스트·아이콘 (홈 화면에 추가 → 독립 앱처럼 실행)
scripts/update_menu.py   PlanEAT Choice 공개 API → docs/data.json 생성기
scripts/make_icons.py    앱 아이콘(도시락) PNG 생성기 — docs/, android/ mipmap-*
android/                 WebView 앱 (Kotlin 없이 Java, minSdk 24, targetSdk 34)
.github/workflows/
  update-menu.yml        매주 월요일 07:30 KST 식단 자동 갱신 → 커밋
  build-apk.yml          android/ 변경 시 APK 빌드 → Artifact + Release(latest)
```

## 식단 자동 갱신

```bash
python3 scripts/update_menu.py            # 오늘부터 14일치
python3 scripts/update_menu.py --days 21  # 기간 지정
```

`PlanEAT Choice`(`https://m.planeatchoice.net/v2/portal/dailyMenu`)의 수원 사업장 중식(`mealCd=2`)을 10개 식당에 대해 조회해
`docs/data.json` 을 다시 씁니다. 앱 화면에는 이 데이터의 출처를 맨 아래 작은 글씨로만 표시합니다. 사진은 `https://m.planeatchoice.net/images/{WELS|SHIN}/thumb/...` 절대 URL 로 들어갑니다.
GitHub Actions(`update-menu.yml`)가 매주 월요일 07:30 KST 에 이 스크립트를 돌려 바뀐 내용을 자동 커밋합니다.

## APK 빌드

`android/` 를 고쳐 `main` 에 올리면 Actions 가 `./gradlew assembleDebug` 로 빌드해
`PlanEAT-Menu.apk` 를 Artifact 와 Release(`latest` 태그)에 함께 올립니다(파일명은 링크 호환용).

```bash
cd android && ./gradlew assembleDebug   # 산출물: app/build/outputs/apk/debug/app-debug.apk
```
