"""한글로 찾을 수 있게 붙이는 이름"""
KO = dict(x.split("=") for x in """AAPL=애플,MSFT=마이크로소프트,NVDA=엔비디아,GOOGL=알파벳(구글) A,GOOG=알파벳(구글) C,AMZN=아마존,META=메타,TSLA=테슬라,AVGO=브로드컴,TSM=TSMC,AMD=AMD,
NFLX=넷플릭스,PLTR=팔란티어,MU=마이크론,INTC=인텔,QCOM=퀄컴,ORCL=오라클,CRM=세일즈포스,ADBE=어도비,ASML=ASML,ARM=ARM,SMCI=슈퍼마이크로,COIN=코인베이스,MSTR=스트래티지,HOOD=로빈후드,
SMR=뉴스케일파워,OKLO=오클로,RKLB=로켓랩,IONQ=아이온큐,RGTI=리게티,QBTS=디웨이브,LLY=일라이릴리,UNH=유나이티드헬스,JNJ=존슨앤드존슨,PFE=화이자,COST=코스트코,WMT=월마트,KO=코카콜라,PEP=펩시코,
MCD=맥도날드,SBUX=스타벅스,NKE=나이키,DIS=디즈니,V=비자,MA=마스터카드,JPM=JP모건,BAC=뱅크오브아메리카,BRK-B=버크셔해서웨이 B,XOM=엑슨모빌,CVX=셰브론,BA=보잉,CAT=캐터필러,GE=GE 에어로스페이스,GEV=GE 버노바,
LMT=록히드마틴,UBER=우버,ABNB=에어비앤비,SHOP=쇼피파이,PYPL=페이팔,SOFI=소파이,RIVN=리비안,NIO=니오,BABA=알리바바,PDD=핀둬둬,CPNG=쿠팡,O=리얼티인컴,T=AT&T,VZ=버라이즌,CRWD=크라우드스트라이크,PANW=팔로알토,
SNOW=스노우플레이크,NOW=서비스나우,DELL=델,IBM=IBM,CSCO=시스코,TXN=텍사스인스트루먼트,AMAT=어플라이드머티리얼즈,LRCX=램리서치,VRT=버티브,CEG=컨스텔레이션,VST=비스트라,JOBY=조비,ACHR=아처,NVO=노보노디스크,MRK=머크,
SPY=SPY (S&P 500),QQQ=QQQ (나스닥 100),VOO=VOO (S&P 500),VTI=VTI (미국 전체),QLD=QLD (나스닥 2배),TQQQ=TQQQ (나스닥 3배),SSO=SSO (S&P 2배),SCHD=SCHD (미국 배당),SGOV=SGOV (초단기 국채),TLT=TLT (장기 국채),GLDM=GLDM (금),GLD=GLD (금),TSLL=TSLL (테슬라 2배),NVDL=NVDL (엔비디아 2배),SOXL=SOXL (반도체 3배),SOXX=SOXX (반도체),SMH=SMH (반도체),JEPI=JEPI (월배당),JEPQ=JEPQ (나스닥 월배당),ETHU=ETHU (이더리움 2배),IBIT=IBIT (비트코인),
005930.KS=삼성전자,005935.KS=삼성전자우,000660.KS=SK하이닉스,005380.KS=현대차,000270.KS=기아,035420.KS=NAVER,035720.KS=카카오,005490.KS=POSCO홀딩스,012450.KS=한화에어로스페이스,034020.KS=두산에너빌리티,033780.KS=KT&G,011200.KS=HMM""".replace("\n", "").split(","))
WORDS = [("에스케이", "SK"), ("엘지", "LG"), ("케이티", "KT"), ("씨제이", "CJ"), ("지에스", "GS"), ("엘에스", "LS"), ("에이치디", "HD"), ("케이비", "KB"), ("에쓰-오일", "S-Oil"), ("포스코", "POSCO")]
