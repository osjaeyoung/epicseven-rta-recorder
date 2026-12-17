# 실레나 자동 기록기

한국어 STOVE 에픽세븐 PC 클라이언트의 월드 아레나 밴픽과 결과를 내 컴퓨터에 기록합니다. 게임 창을 읽기만 하며 픽, 밴, 전투에 입력을 보내지 않습니다.

**[Windows 64비트 다운로드](https://github.com/osjaeyoung/epicseven-rta-recorder/releases/latest)** · [사용법](사용법.txt)

## 시작하기

1. 릴리스의 **EpicSeven-RTA-Recorder-v1.1.0-win64.zip** 파일을 받고 ZIP **전체**를 새 폴더에 풉니다. GitHub가 자동으로 제공하는 Source code는 개발용입니다.
2. `_internal` 폴더와 같은 위치의 **실레나 자동 기록기.exe**를 더블클릭합니다. 실행 파일은 관리자 권한을 요청합니다. 출처와 체크섬을 확인한 뒤 Windows의 사용자 계정 컨트롤 창에서 승인하세요. 설치나 부팅 시 자동 시작은 하지 않습니다.
3. 한국어 STOVE PC 게임 창을 하나만 열고 평소처럼 플레이합니다. 게임은 최소화하지 말고 가로세로 비율을 16:9로 유지하세요. 최소 해상도는 640×360, 권장은 1280×720입니다. 기록기 창은 최소화할 수 있습니다.
4. **전적 열기**를 누릅니다. 게임마다 따로 누를 필요가 없습니다. 처음에는 기록이 없으며 승패가 확인되면 열린 브라우저 화면에도 반영됩니다.

## 전적표에서 볼 수 있는 항목

| 화면 | 내용 |
| --- | --- |
| 종합 전적 | 선픽·후픽 승률, 승점 추이, 최근 경기, 개전 규칙 |
| 영웅 분석 | 픽·밴·출전, 승률, 3픽 보호, 함께 쓴 영웅과 상대 영웅 |
| 조합 분석 | 2~4인 조합과 맞대결, 팀별 영웅 조건 필터 |
| 밴 분석 | 양 팀의 프리밴·최종 밴과 보호픽 |
| 경기 기록 | 검색, 상세 픽 순서, 원본 화면, CSV 저장 |

영웅 승률은 최종 밴 이후 실제 출전한 판을 기준으로 계산합니다. 상대 영웅이 표시된 통계도 내 승률입니다. 영웅을 몰라도 승패가 확실하면 경기 승률에는 포함합니다. 결과가 불확실한 경기는 대기 상태로 두며, 상세 창은 닫을 때 새 경기로 갱신합니다.

## 기록과 개인정보

- 게임 기록은 `%USERPROFILE%\Documents\FribbelsOptimizerSaves\실레나_자동기록`에 저장됩니다. Fribbels 설치는 필요하지 않습니다.
- 기존 기록은 그대로 읽습니다. 업데이트할 때는 새 폴더에 배포본을 풀고 이전 버전을 닫아 주세요.
- **기록 폴더 열기**에서 날짜별 경기목록과 원본 이미지를 볼 수 있습니다. 양측 닉네임이 포함될 수 있습니다. 녹화 자료나 전적을 GitHub로 전송하지 않습니다.
- 프로필 이름과 대표 영웅은 브라우저에만 저장합니다. 별도 계정 로그인은 필요하지 않습니다.
- 자동 버전 확인을 위해 GitHub에 접속합니다. [업데이트 설정](update-policy.json)에서 최소 지원 버전과 권장 버전을 따로 관리합니다. 필수 업데이트 안내가 표시되면 [릴리스](https://github.com/osjaeyoung/epicseven-rta-recorder/releases/latest)에서 새 버전을 받으세요.
- 보안상 압축 파일은 본인이 관리하는 위치에 해제하세요. 다른 사람이 수정할 수 있는 폴더에서 관리자 권한으로 실행하지 마세요. 현재 배포본에는 코드 서명이 없습니다.

## 한계

게임 창 위치와 크기는 변경할 수 있지만 앱플레이어, 모바일, 다른 언어 UI는 지원하지 않습니다. 화면 전환, 연출, 전투 도중 종료, 신규 영웅 또는 스킨으로 인식이 누락될 수 있습니다. 클라이언트 업데이트 뒤 문제가 생기면 기록 폴더의 해당 경기 이미지를 먼저 확인해 주세요.

## 소스에서 실행 및 빌드

Windows x64, Python 3.12 기준입니다. PowerShell에서 다음 명령을 실행합니다.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe main.py
```

소스 실행은 현재 터미널의 권한으로 동작합니다. 관리자 권한 요청은 아래 명령으로 만든 배포 EXE에 적용됩니다.

```powershell
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm ".\실레나 자동 기록기.spec"
.\.venv\Scripts\python.exe package_release.py
```

빌드 결과는 `dist\EpicSeven-RTA-Recorder`, 압축 파일과 SHA-256은 `release`에 생성됩니다. 권한을 요청하는 앱을 임시 폴더에 풀지 않도록 [PyInstaller의 폴더 배포 방식](https://pyinstaller.org/en/stable/operating-mode.html#how-the-one-file-program-works)을 사용합니다.

이 프로젝트는 에픽세븐의 공식 서비스와 무관한 팬 제작 도구입니다. 게임 명칭과 영웅 이미지의 권리는 각 권리자에게 있습니다.
