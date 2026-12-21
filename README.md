# 🎬 shopping-shorts-auto (쿠팡 파트너스 자동 쇼핑 쇼츠 뼈대)

컴퓨터를 꺼둬도 **GitHub Actions**가 매일 정해진 시간에 **상품 이미지 → 한국어 TTS 음성 + 자막 → 9:16 쇼츠 MP4 렌더링 → 유튜브 업로드**까지 자동으로 처리하는 뼈대 프로젝트입니다.

---

## 1. 저장소에 파일 올리기 (최초 1회)

1. 압축을 푼 폴더 안의 파일들을 모두 선택합니다. (`.github` 폴더 포함!)
2. GitHub 저장소(`slion982-maker/shopping-shorts-auto`) 첫 화면에서 **`uploading an existing file`** 링크를 누릅니다.
3. 파일들을 드래그해서 올린 뒤 아래 초록색 **`Commit changes`** 버튼을 누릅니다.
   - *참고*: 윈도우/맥에서 `.github` 숨김 폴더가 드래그로 안 올라가면, GitHub 화면 상단 `Add file` → `Create new file`로 `.github/workflows/daily_shorts.yml` 경로를 직접 입력해 붙여넣으시면 됩니다.

---

## 2. 영상이 바로 만들어지는지 무료 테스트하기 (유튜브 연동 전)

1. GitHub 저장소 상단 **`Actions`** 탭 클릭
2. 왼쪽에서 **`Daily Shopping Shorts`** 선택 → 오른쪽 **`Run workflow`** 클릭 → 초록색 **`Run workflow`** 실행
3. 약 1~2분 뒤 실행이 끝나면, 해당 실행 기록 맨 아래 **`Artifacts`**에서 `rendered-short`를 눌러 완성된 **MP4 쇼츠 영상**을 다운로드해 확인하세요!

---

## 3. 유튜브 자동 업로드 연결하기 (준비되셨을 때)

유튜브 채널(@누룩송이)에 자동으로 올리려면 Google Cloud에서 OAuth 클라이언트 정보를 발급받아 GitHub Secrets에 넣어야 합니다.

1. [Google Cloud Console](https://console.cloud.google.com/)에서 새 프로젝트 생성 → **YouTube Data API v3** 사용 설정
2. **OAuth 동의 화면** 설정 (테스트 사용자에 본인 구글 이메일 추가) → **사용자 인증 정보 → OAuth 클라이언트 ID (데스크톱 앱)** 생성
3. 내 컴퓨터에서 `pip install google-auth-oauthlib` 후 `python get_youtube_token.py` 실행해 `YT_REFRESH_TOKEN` 발급
4. GitHub 저장소 **Settings → Secrets and variables → Actions → New repository secret**에 아래 3개 등록:
   - `YT_CLIENT_ID`
   - `YT_CLIENT_SECRET`
   - `YT_REFRESH_TOKEN`

> 기본 설정은 **`private`(비공개)** 업로드입니다. 처음 며칠은 비공개로 올라간 영상을 유튜브 스튜디오에서 확인한 뒤 공개로 전환하세요!

---

## 4. 상품 추가하기 (`products.json`)

`products.json`에 새 항목을 추가하고, 이미지 파일은 `assets/` 폴더에 넣어두면 순서대로 아직 안 올린(`"used": false`) 항목을 1개씩 꺼내 영상을 만듭니다.
(이미지가 없어도 테스트 실행 시 기본 안내 카드 이미지가 자동 생성됩니다.)
