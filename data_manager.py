# /AutoTradingSystem/data_manager.py
import pandas as pd
import os
from datetime import datetime

class DataManager:
    """
    모든 거래 기록 및 시스템 로그를 Parquet 형식으로 저장하고 관리합니다.
    """
    def __init__(self, log_dir="logs"):
        self.log_dir = log_dir
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)
            print(f"로그 저장 디렉토리 '{self.log_dir}'를 생성했습니다.")

    def log_trade(self, strategy_name, order_type, stock_code, stock_name, price, quantity):
        """
        단일 거래 내역을 로그 파일에 기록합니다.
        """
        try:
            log_data = {
                'timestamp': [datetime.now()],
                'strategy': [strategy_name],
                'order_type': [order_type], # 'BUY' or 'SELL'
                'stock_code': [stock_code],
                'stock_name': [stock_name],
                'price': [price],
                'quantity': [quantity]
            }
            new_df = pd.DataFrame(log_data)
            
            # 오늘 날짜로 로그 파일 경로 생성
            today_str = datetime.now().strftime('%Y-%m-%d')
            file_path = os.path.join(self.log_dir, f"trade_log_{today_str}.parquet")

            if os.path.exists(file_path):
                # 기존 파일이 있으면 데이터를 추가
                existing_df = pd.read_parquet(file_path)
                combined_df = pd.concat([existing_df, new_df], ignore_index=True)
            else:
                # 파일이 없으면 새로 생성
                combined_df = new_df

            # Parquet 파일로 저장 (pyarrow 엔진 사용)
            combined_df.to_parquet(file_path, engine='pyarrow')
            print(f"[{datetime.now().strftime('%H:%M:%S')}] 거래 기록 저장 완료: {order_type} {stock_name}")

        except Exception as e:
            print(f"거래 기록 저장 중 에러 발생: {e}")
