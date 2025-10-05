# /AutoTradingSystem/strategies/strategy_trend.py
import time
import pandas as pd
from config import TREND_FOLLOWING_STRATEGY as config
from api_handler import CybosAPI
from data_manager import DataManager # 데이터 관리자 임포트

# --- 초기 설정 ---
# 각 모듈이 독립적으로 API 및 데이터 로거 인스턴스를 갖도록 설정
api = CybosAPI()
data_logger = DataManager()

# --- 전역 변수 ---
# 이 모듈 내에서만 사용하는 변수들
g_holding_positions = {}
g_triggered_stocks = set() 

def run():
    """트렌드 추종 전략의 메인 실행 함수"""
    if not config['ENABLED']:
        return

    print(f"\n[{time.strftime('%H:%M:%S')}] ====== 트렌드 추종 모드 실행 ======")
    
    try:
        # --- 임무 1: 보유 포지션 감시 및 매도 처리 ---
        monitor_and_sell_positions()

        # --- 임무 2: 신규 종목 탐색 및 매수 처리 ---
        search_and_buy_stocks()

    except Exception as e:
        print(f"트렌드 추종 모드 실행 중 에러 발생: {e}")

def monitor_and_sell_positions():
    """보유 중인 포지션을 감시하고 매도 조건을 확인합니다."""
    if not g_holding_positions:
        return

    print("--- [보유 포지션 감시] ---")
    for code, info in list(g_holding_positions.items()):
        print(f"감시 중: {info['name']}({code})")
        chart_data = api.get_1min_chart_data(code, count=5)
        if len(chart_data) < 5:
            continue

        df = pd.DataFrame(chart_data)
        df['5ma'] = df['close'].rolling(window=5).mean().fillna(0)
        
        latest_close = df.iloc[-1]['close']
        five_ma = df.iloc[-1]['5ma']

        # 매도 규칙: 종가가 5분 이동평균선을 하향 이탈했는가?
        if latest_close < five_ma:
            print(f"★★★★★ [{info['name']}] 매도 신호 포착! (종가 {latest_close} < 5분 이평 {five_ma}) ★★★★★")
            if api.sell_order(code, info['quantity']): # 시장가 매도
                # 매도 성공 시 로그 기록
                data_logger.log_trade(
                    strategy_name="Trend-Following",
                    order_type="SELL",
                    stock_code=code,
                    stock_name=info['name'],
                    price=latest_close, # 매도 시점의 현재가
                    quantity=info['quantity']
                )
                del g_holding_positions[code]
        else:
            print(f"매도 조건 불충족 (종가 {latest_close} >= 5분 이평 {five_ma})")
        
        time.sleep(0.5)

def search_and_buy_stocks():
    """새로운 매수 대상을 탐색하고 조건을 확인합니다."""
    print("--- [신규 종목 탐색] ---")
    target_stocks = []
    for market in config['TARGET_MARKET']:
        market_name = 'KOSPI' if 'KOSPI' in market else 'KOSDAQ'
        target_stocks.extend(api.get_top_stocks_by_value(market_name, count=20))
    
    unique_stocks = {stock['code']: stock for stock in target_stocks}.values()
    
    for stock in unique_stocks:
        stock_code = stock['code']
        
        if stock_code in g_triggered_stocks or stock_code in g_holding_positions:
            continue

        print(f"탐색 중: {stock['name']}({stock_code})")
        chart_data = api.get_1min_chart_data(stock_code, count=30)
        if len(chart_data) < 20: continue # 안정적인 계산을 위해 최소 20개 캔들 확보

        df = pd.DataFrame(chart_data)
        df['5ma'] = df['close'].rolling(window=5).mean()
        
        # 장중 고점은 최근 30분 데이터 내에서 계산
        day_high = df['high'].max()

        # 최근 두 개의 캔들 정보
        latest_candle = df.iloc[-1]
        previous_candle = df.iloc[-2]

        # 매수 신호 규칙
        is_breakout = previous_candle['high'] >= day_high # 직전 캔들이 장중 고점을 터치하거나 돌파
        is_pullback = (latest_candle['low'] > latest_candle['5ma']) and \
                      (latest_candle['close'] < latest_candle['open']) # 현재 캔들이 5ma 위에서 형성된 음봉(눌림목)

        if is_breakout and is_pullback:
            print(f"★★★★★ [{stock['name']}] 매수 신호 포착! ★★★★★")
            price = api.get_current_price(stock_code)
            if price == 0: continue
            
            quantity = int(config['INVESTMENT_AMOUNT'] / price)
            if quantity < 1: continue
            
            if api.buy_order(stock_code, quantity, price): # 지정가 매수
                # 매수 성공 시 로그 기록
                data_logger.log_trade(
                    strategy_name="Trend-Following",
                    order_type="BUY",
                    stock_code=stock_code,
                    stock_name=stock['name'],
                    price=price,
                    quantity=quantity
                )
                g_holding_positions[stock_code] = {'name': stock['name'], 'quantity': quantity, 'buy_price': price}
                g_triggered_stocks.add(stock_code)
                print(f"매수 완료. [{stock['name']}] 보유 목록에 추가됨.")
        
        time.sleep(0.5)

