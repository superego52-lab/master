# /AutoTradingSystem/backtester.py
import pandas as pd
import os
from api_handler import CybosAPI

class Backtester:
    """
    거래 로그를 바탕으로 전략의 과거 성과를 시뮬레이션하고 분석합니다.
    """
    def __init__(self, log_dir="logs"):
        self.log_dir = log_dir
        self.api = CybosAPI()
        self.trade_logs = self._load_trade_logs()

    def _load_trade_logs(self):
        """logs 디렉토리의 모든 Parquet 로그 파일을 읽어 하나의 DataFrame으로 합칩니다."""
        all_logs = []
        if not os.path.exists(self.log_dir):
            print(f"'{self.log_dir}' 디렉토리를 찾을 수 없습니다.")
            return pd.DataFrame()

        for file_name in os.listdir(self.log_dir):
            if file_name.endswith(".parquet"):
                file_path = os.path.join(self.log_dir, file_name)
                df = pd.read_parquet(file_path)
                all_logs.append(df)
        
        if not all_logs:
            print("분석할 거래 로그 파일이 없습니다.")
            return pd.DataFrame()
        
        combined_logs = pd.concat(all_logs, ignore_index=True)
        print(f"총 {len(combined_logs)}개의 거래 기록을 불러왔습니다.")
        return combined_logs

    def run(self):
        """백테스팅을 실행하고 결과를 출력합니다."""
        if self.trade_logs.empty:
            return

        # 현재는 '트렌드 추종' 전략에 대한 백테스팅만 지원
        trend_trades = self.trade_logs[self.trade_logs['strategy'] == 'Trend-Following'].copy()
        
        if trend_trades.empty:
            print("'Trend-Following' 전략에 대한 거래 기록이 없습니다.")
            return

        print("\n====== '트렌드 추종' 전략 백테스팅 시작 ======")
        results = self._simulate_trend_following(trend_trades)
        self._display_summary(results)

    def _simulate_trend_following(self, trades):
        """트렌드 추종 전략의 거래를 시뮬레이션합니다."""
        buy_logs = trades[trades['order_type'] == 'BUY'].reset_index()
        results = []

        for index, buy in buy_logs.iterrows():
            print(f"\n[{index + 1}/{len(buy_logs)}] '{buy['stock_name']}' 거래 시뮬레이션 시작 (매수가: {buy['price']})")
            
            # 매수 시점 이후의 1분봉 데이터 300개를 가져와서 매도 시점 찾기
            chart_data = self.api.get_1min_chart_data(buy['stock_code'], count=300)
            if not chart_data:
                print("  -> 차트 데이터 조회 실패. 시뮬레이션을 건너뜁니다.")
                continue

            df = pd.DataFrame(chart_data)
            df['timestamp'] = pd.to_datetime(df['date'].astype(str) + df['time'].astype(str).str.zfill(4), format='%Y%m%d%H%M')
            df = df[df['timestamp'] > buy['timestamp']].copy() # 매수 시점 이후 데이터만 사용
            df['5ma'] = df['close'].rolling(window=5).mean()

            sell_price = 0
            for _, candle in df.iterrows():
                # 매도 조건: 종가가 5분 이평선을 하향 이탈
                if candle['close'] < candle['5ma']:
                    sell_price = candle['close']
                    print(f"  -> 매도 조건 충족! (종가 {candle['close']} < 5MA {candle['5ma']})")
                    break
            
            if sell_price == 0:
                print("  -> 기간 내 매도 조건이 충족되지 않았습니다.")
                sell_price = df.iloc[-1]['close'] # 기간 마지막 종가를 매도가로 간주

            pnl = (sell_price - buy['price']) * buy['quantity']
            pnl_percent = ((sell_price / buy['price']) - 1) * 100
            
            results.append({
                'stock_name': buy['stock_name'],
                'buy_price': buy['price'],
                'sell_price': sell_price,
                'pnl': pnl,
                'pnl_percent': pnl_percent
            })
            print(f"  -> 시뮬레이션 결과: 매도가 {sell_price}, 손익 {pnl:,.0f}원 ({pnl_percent:.2f}%)")

        return results

    def _display_summary(self, results):
        """백테스팅 결과 요약 출력"""
        if not results:
            print("분석할 시뮬레이션 결과가 없습니다.")
            return

        df = pd.DataFrame(results)
        total_trades = len(df)
        winning_trades = len(df[df['pnl'] > 0])
        losing_trades = total_trades - winning_trades
        win_rate = (winning_trades / total_trades) * 100 if total_trades > 0 else 0
        
        total_pnl = df['pnl'].sum()
        avg_pnl_percent = df['pnl_percent'].mean()
        
        print("\n\n" + "="*50)
        print("          백테스팅 최종 결과 요약")
        print("="*50)
        print(f" 총 거래 횟수: {total_trades}회")
        print(f" 수익 거래: {winning_trades}회")
        print(f" 손실 거래: {losing_trades}회")
        print(f" 승률: {win_rate:.2f}%")
        print("-" * 50)
        print(f" 총 손익: {total_pnl:,.0f}원")
        print(f" 평균 수익률: {avg_pnl_percent:.2f}%")
        print("="*50)

# --- 메인 실행부 ---
if __name__ == "__main__":
    # 이 스크립트를 직접 실행하면 백테스팅이 시작됩니다.
    backtester = Backtester()
    backtester.run()
