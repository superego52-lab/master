# /AutoTradingSystem/main.py
import time
import datetime
import keyboard
import config
from strategies import strategy_scalping, strategy_trend
from api_handler import CybosAPI

def main():
    """자동매매 시스템의 메인 실행 함수"""
    print("="*40)
    print("Cybos Hybrid 자동매매 시스템을 시작합니다.")
    print(f"모의투자 모드: {config.PAPER_TRADING_MODE}")
    print("="*40)

    api = CybosAPI()

    # --- 즉시 실행 또는 예약 실행 분기 처리 ---
    if not config.IMMEDIATE_EXECUTION and config.TIME_CONTROL_ENABLED:
        print(f"스케줄 모드로 실행합니다. 매매 시작 시간({config.START_TIME})까지 대기합니다.")
        while datetime.datetime.now().strftime("%H:%M:%S") < config.START_TIME:
            time.sleep(1)
        print("지정된 매매 시작 시간에 도달했습니다.")
    else:
        print("즉시 실행 모드로 시작합니다.")

    try:
        while True:
            current_dt = datetime.datetime.now()
            current_time = current_dt.strftime("%H:%M:%S")

            # --- 비상 종료 확인 ---
            if config.EMERGENCY_EXIT_KEY and keyboard.is_pressed(config.EMERGENCY_EXIT_KEY):
                print(f"!!! 비상 종료 키({config.EMERGENCY_EXIT_KEY}) 감지 !!!")
                break

            # --- [수정] 시간 제어 스위치에 따라 실행 모드 분리 ---
            if config.TIME_CONTROL_ENABLED:
                # --- A. 정상 거래 모드 ---
                if not (config.START_TIME <= current_time < config.END_TIME):
                    print(f"\r현재 시간({current_time})은 거래 시간이 아닙니다. 대기 중...", end="")
                    time.sleep(1)
                    continue

                # Phase 1: 스캘핑
                if config.SCALPING_STRATEGY['ENABLED'] and \
                   config.SCALPING_STRATEGY['START_TIME'] <= current_time < config.SCALPING_STRATEGY['END_TIME']:
                    strategy_scalping.run()

                # Phase 2: 트렌드 추종
                if config.TREND_FOLLOWING_STRATEGY['ENABLED'] and \
                   config.TREND_FOLLOWING_STRATEGY['START_TIME'] <= current_time < config.TREND_FOLLOWING_STRATEGY['END_TIME']:
                    strategy_trend.run()

                # 일괄 청산 시간 확인
                if config.LIQUIDATION_TIME <= current_time:
                    print("지정된 일괄 청산 시간이 되어 시스템을 안전하게 종료합니다.")
                    break
            
            else:
                # --- B. 테스트 모드 ---
                print(f"\n[{current_time}] 테스트 모드 실행 중...")
                # 여기에 테스트하고 싶은 함수를 자유롭게 호출하세요.
                # 예시: 5초마다 계좌 잔고 조회 테스트
                api.get_my_account_balance()
                time.sleep(5) # 5초 대기 후 다음 테스트 실행

    except Exception as e:
        print(f"메인 루프에서 예외 발생: {e}")
    
    finally:
        # --- 시스템 종료 절차 ---
        print("\n" + "="*40)
        print("시스템 종료 절차를 시작합니다.")
        if not config.PAPER_TRADING_MODE: # 모의투자가 아닐 때만 실제 매도 실행
            api.liquidate_all_positions()
        else:
            print("모의투자 모드이므로 실제 일괄 매도는 실행하지 않습니다.")
        print("자동매매 시스템을 종료합니다.")
        print("="*40)


if __name__ == "__main__":
    main()
