# /AutoTradingSystem/strategies/strategy_scalping.py
import time
from config import SCALPING_STRATEGY as config
from api_handler import CybosAPI
from data_manager import DataManager # 데이터 관리자 임포트

# --- 초기 설정 ---
api = CybosAPI()
data_logger = DataManager() # 데이터 로거 인스턴스 생성

# --- 전역 변수 ---
# 당일 스캘핑으로 매매한 종목 (중복 매매 방지)
g_scalping_triggered = set()

def run():
    """스캘핑 전략의 메인 실행 함수"""
    if not config['ENABLED']:
        return
    
    print(f"\n[{time.strftime('%H:%M:%S')}] ====== 스캘핑 모드 실행 ======")
    
    try:
        # 1. 대상 종목 탐색 (KOSDAQ 150 거래대금 상위)
        target_stocks = api.get_top_stocks_by_value(config['TARGET_MARKET'], count=10)
        
        for stock in target_stocks:
            stock_code = stock['code']
            
            if stock_code in g_scalping_triggered:
                continue

            # 2. 실시간 시그널 확인
            signals = api.get_scalping_signals(stock_code)
            if not signals:
                continue
                
            print(f"스캘핑 감시: {stock['name']} | 거래강도: {signals['trade_intensity']}, 매도1호가잔량: {signals['ask_volume']}")

            # 3. 매수 신호 판단 (임계값은 테스트를 통해 튜닝 필요)
            is_intensity_spike = signals['trade_intensity'] > 1000 # 예시: 순간 체결량이 1000 이상
            is_wall_collapse = signals['ask_volume'] < 100 # 예시: 매도벽 잔량이 100주 미만
            
            if is_intensity_spike and is_wall_collapse:
                print(f"★★★★★ [{stock['name']}] 스캘핑 매수 신호 포착! ★★★★★")
                
                price = signals['ask_price']
                quantity = int(config['INVESTMENT_AMOUNT'] / price)
                if quantity < 1: continue

                # 4. 매수 주문 실행
                if api.buy_order(stock_code, quantity, price): # 지정가 매수
                    # [추가] 매수 성공 시 로그 기록
                    data_logger.log_trade(
                        strategy_name="Scalping",
                        order_type="BUY",
                        stock_code=stock_code,
                        stock_name=stock['name'],
                        price=price,
                        quantity=quantity
                    )
                    g_scalping_triggered.add(stock_code)
                    print(f"매수 성공. [{stock['name']}] 5초간 매도 감시 시작...")
                    
                    # 5. 초고속 매도 감시
                    monitor_and_sell(stock_code, stock['name'], price, quantity)
            
            time.sleep(0.3) # 각 종목 조회 사이의 최소 딜레이
            
    except Exception as e:
        print(f"스캘핑 모드 실행 중 에러 발생: {e}")

def monitor_and_sell(stock_code, stock_name, buy_price, quantity):
    """매수 직후 5초간 현재가를 추적하며 매도 조건을 판단합니다."""
    start_time = time.time()
    
    while time.time() - start_time < config['TIME_CUT']:
        current_price = api.get_current_price(stock_code)
        if current_price == 0:
            time.sleep(0.2)
            continue
            
        profit_rate = ((current_price / buy_price) - 1) * 100
        print(f"\r[{stock_code}] 감시 중... 현재가: {current_price}, 수익률: {profit_rate:.2f}%", end="")

        # 매도 조건 확인 (수익 실현 또는 손실 제한)
        should_sell = False
        order_type = "SELL"
        if profit_rate >= config['PROFIT_CUT']:
            print(f"\n★★★★★ [{stock_code}] 수익 실현! (+{profit_rate:.2f}%) ★★★★★")
            should_sell = True
        elif profit_rate <= config['LOSS_CUT']:
            print(f"\n★★★★★ [{stock_code}] 손실 제한! ({profit_rate:.2f}%) ★★★★★")
            should_sell = True
        
        if should_sell:
            if api.sell_order(stock_code, quantity): # 시장가 매도
                # [추가] 매도 성공 시 로그 기록
                data_logger.log_trade(
                    strategy_name="Scalping",
                    order_type=order_type,
                    stock_code=stock_code,
                    stock_name=stock_name,
                    price=current_price,
                    quantity=quantity
                )
            return
            
        time.sleep(0.2)
    
    # 시간 제한 (Time-Cut)
    print(f"\n★★★★★ [{stock_code}] 시간 제한! ({config['TIME_CUT']}초 경과) ★★★★★")
    if api.sell_order(stock_code, quantity): # 시장가 매도
        # [추가] 매도 성공 시 로그 기록
        final_price = api.get_current_price(stock_code)
        data_logger.log_trade(
            strategy_name="Scalping",
            order_type="SELL_TIMECUT", # 매도 타입 구분
            stock_code=stock_code,
            stock_name=stock_name,
            price=final_price if final_price > 0 else buy_price,
            quantity=quantity
        )

