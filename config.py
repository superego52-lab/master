# /AutoTradingSystem/config.py

# -----------------------------------------------------------------
# [1] 마스터 제어 스위치 (Master Control)
# -----------------------------------------------------------------
SYSTEM_ACTIVATED = True          # True일 때만 시스템 전체가 작동
PAPER_TRADING_MODE = False        # True이면 모의투자, False이면 실전투자

# -----------------------------------------------------------------
# [2] 계정 및 API 설정 (Account & API Settings)
# -----------------------------------------------------------------
# 실제 계좌번호와 상품코드를 입력해야 합니다.
# 계좌번호 앞자리가 8자리인 경우, 뒷자리 2자리를 포함하여 총 10자리로 입력
ACCOUNT_NUMBER = "157111514"
ACCOUNT_PRODUCT_CODE = "여기에-상품코드-입력"


# -----------------------------------------------------------------
# [3] 시간 및 종료 제어 (Time & Exit Control)
# -----------------------------------------------------------------
TIME_CONTROL_ENABLED = False      # 시간 제어 기능 사용 여부

# [추가] 즉시 실행 모드 스위치
# True: START_TIME 무시하고 즉시 매매 로직 시작
# False: START_TIME까지 대기 후 매매 로직 시작
IMMEDIATE_EXECUTION = True

START_TIME = "09:00:00"          # 매매 시작 시간
END_TIME = "10:00:00"            # 매매 종료 시간 (이 시간 이후 신규 진입 안함)
LIQUIDATION_TIME = "10:10:00"  # 일괄 청산 시간

EMERGENCY_EXIT_KEY = 'q'         # 'q' 키를 누르면 비상 종료 및 일괄 매도


# -----------------------------------------------------------------
# [4] 핵심 매매 전략 모듈 스위치 (Strategy Modules)
# -----------------------------------------------------------------
# Phase 1: 스캘핑 전략
SCALPING_STRATEGY = {
    'ENABLED': True,
    'START_TIME': "09:00:00",
    'END_TIME': "09:10:00",
    'TARGET_MARKET': 'KOSDAQ_150', # KOSDAQ_150, KOSPI_200 등
    'INVESTMENT_AMOUNT': 100000,  # 종목당 투자 금액
    'PROFIT_CUT': 1.5,             # 수익 실현 (%)
    'TIME_CUT': 5,                 # 보유 시간 제한 (초)
    'LOSS_CUT': -1.0,              # 손실 제한 (%)
}

# Phase 2: 트렌드 추종 전략
TREND_FOLLOWING_STRATEGY = {
    'ENABLED': True,
    'START_TIME': "09:10:00",
    'END_TIME': "10:00:00",
    'TARGET_MARKET': ['KOSPI_TOP', 'KOSDAQ_150_LEADERS'],
    'INVESTMENT_AMOUNT': 100000,  # 종목당 투자 금액
    'PROFIT_CUT': 4.0,             # 수익 실현 (%)
    'LOSS_CUT_RULE': '5MA_BREAK'   # 5분 이평선 이탈 시 손절
}