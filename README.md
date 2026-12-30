# 오늘의 주식

휴대폰 사파리에서 여는 주식 앱이에요. 시황, 추천 종목, 뉴스, 내 주식 조언을 보여 줘요. 처음 열면 성향 테스트 5문항으로 레버리지를 넣을지 판단하고, 성향에 맞는 ETF 포트폴리오를 추천해요. 안정·공격 막대를 옮기거나 종목을 넣고 빼면 점수가 바로 바뀌어요.

- 입력한 종목, 평단가, 테스트 답, 포트폴리오는 쓰는 사람의 휴대폰에만 저장돼요. 서버로 보내지 않아요.
- 시세와 뉴스는 GitHub가 한국장과 미국장이 열린 동안 30분쯤마다 받아요. 실시간이 아니에요.
- 시세와 뉴스 자료는 잠겨서 올라가고, 입장 코드를 넣어야 풀려요. 코드는 이 저장소에 없어요.
- 계좌 연결도 주문 기능도 없어요. 가격 규칙으로 만든 참고 의견이고 수익을 예측하지 못해요. 투자 판단과 책임은 본인에게 있어요.

| 파일 | 하는 일 |
|---|---|
| `build.py` | 자료 만들기 전체 순서 |
| `fetch.py`, `news.py` | 시세(야후)와 뉴스 제목(구글 뉴스) 받기 |
| `market_score.py` | 시황 점수 |
| `patterns.py` | 컵앤핸들, 급락 후 반등 찾기 |
| `site/profile.js` | 성향 테스트 문항과 레버리지 기준 |
| `site/portfolio.js` | 막대 비중과 포트폴리오 점수 |
| `site/scan.js`, `site/ocr/` | 증권 앱 캡처에서 종목 읽기. 글자 읽기는 [Tesseract.js](https://github.com/naptha/tesseract.js)(Apache 2.0)를 휴대폰 안에서 돌려요. 사진은 보내지 않아요 |
| `site/advice.js` | 내 주식 조언 규칙 |
| `lock.py` | 자료 잠그기, 입장 코드 만들기 |
| `test_build.py`, `test_app.js` | 규칙 검사 |

직접 돌려 보기: `pip install -r requirements.txt && python build.py site`, 그다음 `python -m http.server -d site`. 입장 코드를 바꾸려면 `python lock.py 저장소밖/코드.txt`
