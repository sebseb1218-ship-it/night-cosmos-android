# 🌌 Night Cosmos — 우주 이야기 안드로이드 앱

우주 블로그 **Night Cosmos** (https://nightcosmos.wordpress.com) 를 안드로이드 앱으로 읽을 수 있게 만든 WebView 기반 안드로이드 앱입니다.

- 패키지명: `com.nightcosmos.app`
- minSdk 24 (Android 7.0) / targetSdk 35 (Android 15) / compileSdk 35
- 언어: Java (Android 프레임워크만 사용, 외부 라이브러리 의존성 없음) + 내장 HTML/CSS/JS (`assets/www/`)
- 빌드: GitHub Actions (`ubuntu-latest`, JDK 17) → `app-debug.apk` / `app-release.aab` 아티팩트

## 주요 기능

- **내장 27편 즉시 읽기**: 앱을 처음 켜도 인터넷 없이 바로 읽을 수 있도록 `assets/www/index.html`에 기존 글 27편과 썸네일이 들어 있습니다.
- **WordPress 공개 API 자동 동기화**: 앱이 시작되거나 다시 열리면
  `https://public-api.wordpress.com/wp/v2/sites/nightcosmos.wordpress.com/posts?per_page=100&_embed=1`
  를 조회해 새 글을 목록 맨 위에 추가하고 기기에 캐시(`localStorage`)합니다. (10분 간격 제한, 100% 실패해도 저장된 이야기로 계속 동작)
- **에디토리얼 매거진 UI (라이트 · 다크 듀얼 테마)**: 상단 마스트헤드에 세리프 로고 + 검색·테마 전환 아이콘, 상단에 16:10 사진의 ‘오늘의 추천’ 피처드 카드, 밑줄형 카테고리 탭, 왼쪽 글·오른쪽 둥근 썸네일(88x88)의 매거진 리스트 피드.
  - **라이트 = 페이퍼 에디토리얼** (#FAF8F4 종이 배경 / #FFFFFF 카드 / #1A1B1E 잉크 / 골드 포인트)
  - **다크 = 차분한 밤 서재** (#11151E 슬레이트 / #181D29 카드 / #EAE2D3 크림 / 뮤트 골드 #D4B475)
  - 해·달 아이콘으로 원터치 전환, 선택은 `localStorage`(`nc_theme`)에 저장. 저장값이 없으면 밤 시간대(19~06시) 또는 시스템 테마를 따르고, 전환 시 `AppBridge.setTheme()`로 안드로이드 상태바 아이콘 색까지 함께 바뀝니다.
  - 세리프는 **Hahmlet(OFL)** 을 앱에 내장(`assets/www/fonts`, 사용 글자만 서브셋한 woff2 약 190KB)해 오프라인에서도 동일하게 보입니다.
- **하단 4탭 내비게이션**: 홈(피처드 + 카테고리 탭 + 피드) · 탐색(검색, 오늘 밤 우주 산책 랜덤 추천, 카테고리·태그 모아보기) · 북마크(찜한 글) · 내 서재(독서 진도율, 읽은 글 목록, 글자 크기·서체·테마 설정, 블로그 동기화 상태와 새 글 확인)
- 카테고리 필터(전체·탐사선·행성/위성·별/심우주·관측), 제목·요약·태그 검색
- 즐겨찾기(찜), 읽음 표시와 독서 진도율 — 모두 기기 내부에만 저장
- 글자 크기(작게/보통/크게), 명조/고딕 서체 전환, 읽던 테마를 그대로 따르는 전체 화면 리더
- 외부 링크(블로그 원문·참고 자료)는 외부 브라우저로 열림
- 뒤로가기: 리더 닫기 → 다른 탭이면 홈으로 → 그다음 앱 종료 (`OnBackInvokedCallback` 대응)
- Android 15 엣지투엣지(시스템 바 인셋 패딩) 대응

## 프로젝트 구조

```
.github/workflows/build.yml   GitHub Actions 빌드 워크플로
app/
  build.gradle                앱 모듈 설정 (서명 환경변수 처리 포함)
  src/main/
    AndroidManifest.xml       INTERNET 권한 하나만 사용
    java/com/nightcosmos/app/MainActivity.java   WebView 셸 + JS 브리지
    assets/www/index.html     앱 UI (에디토리얼 듀얼 테마 + 내장 27편 + WordPress API 동기화 JS)
    assets/www/fonts/         Hahmlet 세리프 서브셋 (woff2 + OFL 라이선스)
    assets/www/images/        내장 썸네일 + 기본 이미지
    res/                      아이콘(어댑티브·레거시·라운드), 테마, 문자열
store-listing.md              플레이스토어 등록 문구 + 개인정보처리방침 초안
privacy-policy.md             개인정보처리방침 전문 (블로그 게시용)
store-assets/                 스토어 아이콘 512(화이트 배경 파스텔 행성 원본 포함), 기능 그래픽 1024x500, 스크린샷 (screenshots-v2 = 에디토리얼 UI)
tools/generate_icons.py       스토어 그래픽 재생성 스크립트 (Pillow)
tools/pastel_icon.py          파스텔 행성 원본 → 런처·어댑티브·스토어 아이콘 렌더러
```

## GitHub Actions 빌드

`main` 브랜치에 푸시하거나 Actions 탭에서 **Build Night Cosmos APK & AAB**를 수동 실행하면:

1. JDK 17 + Android SDK platform 35 / build-tools 35.0.0 설치
2. `./gradlew assembleDebug bundleRelease`
3. 아티팩트 업로드
   - `night-cosmos-debug-apk` → `app-debug.apk` (바로 설치해 테스트)
   - `night-cosmos-release-aab` → `app-release.aab` (플레이스토어 업로드용)

### 릴리즈 서명 키 설정 (플레이스토어 업로드 전 필수)

현재 서명 시크릿이 없으면 릴리즈 빌드는 **디버그 키로 서명**되어 파이프라인 검증용으로만 쓸 수 있습니다. 실제 업로드용 `.aab`를 만들려면 저장소 **Settings → Secrets and variables → Actions**에 아래 4개 시크릿을 등록하세요.

| 시크릿 | 내용 |
|---|---|
| `KEYSTORE_BASE64` | 업로드 키스토어 파일을 base64로 인코딩한 값 (`base64 -w0 upload-key.jks`) |
| `KEYSTORE_PASSWORD` | 키스토어 비밀번호 |
| `KEY_ALIAS` | 업로드 키 별칭 (예: `upload`) |
| `KEY_PASSWORD` | 업로드 키 비밀번호 |

업로드 키스토어는 아래처럼 만들 수 있습니다(비밀번호·파일은 절대 저장소에 커밋하지 마세요).

```bash
keytool -genkeypair -v -keystore upload-key.jks -alias upload \
  -keyalg RSA -keysize 2048 -validity 10000
base64 -w0 upload-key.jks   # → KEYSTORE_BASE64 값으로 등록
```

## 로컬에서 빌드하려면

Android Studio(또는 JDK 17 + Android SDK 35)에서 이 폴더를 열고 실행하거나:

```bash
./gradlew assembleDebug          # app/build/outputs/apk/debug/app-debug.apk
./gradlew bundleRelease          # app/build/outputs/bundle/release/app-release.aab
```

## 다음 단계 (플레이 콘솔)

자세한 내용은 [store-listing.md](store-listing.md)를 참고하세요.

1. `KEYSTORE_BASE64` 등 서명 시크릿 등록 → Actions에서 서명된 `app-release.aab` 생성
2. Google Play Console 개발자 계정 등록($25) 및 본인 인증
3. 앱 만들기 → 비공개 테스트(개인 개발자 계정은 테스터 12명·14일) → 정식 출시
4. 스토어 등록 정보(문구·아이콘·스크린샷·개인정보처리방침 URL) 입력
