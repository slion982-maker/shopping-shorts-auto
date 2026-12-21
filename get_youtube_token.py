"""
로컬 컴퓨터에서 1회 실행해 YT_REFRESH_TOKEN을 발급받는 도우미 스크립트입니다.
실행 전 Google Cloud Console에서 OAuth 클라이언트 ID(데스크톱 앱)의 JSON을 받아
같은 폴더에 client_secret.json 으로 저장하세요.
"""
from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]


def main():
    flow = InstalledAppFlow.from_client_secrets_file("client_secret.json", SCOPES)
    creds = flow.run_local_server(port=0)
    print("\n=== GitHub Secrets에 아래 값을 등록하세요 ===")
    print("YT_REFRESH_TOKEN =", creds.refresh_token)


if __name__ == "__main__":
    main()
