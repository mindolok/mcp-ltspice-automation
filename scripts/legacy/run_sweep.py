import sys
import os
import csv
import numpy as np
import PyLTSpice as pyltspice
import matplotlib.pyplot as plt
from matplotlib import font_manager, rc

# 폰트 설정
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

LTSICE_PATH = r"C:\Users\User\AppData\Local\Programs\ADI\LTspice\LTspice.exe"

def save_sweep_to_csv(filename, time, value_labels, data_list):
    """스윕 데이터를 CSV로 저장"""
    try:
        with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            # 헤더: Time, Label1, Label2, ...
            headers = ['Time(s)'] + value_labels
            writer.writerow(headers)
            
            # 데이터 행 작성 (Time, Val1, Val2...)
            # 모든 데이터의 길이가 같다고 가정
            for row in zip(time, *data_list):
                writer.writerow(row)
        print(f"💾 데이터 저장 완료: {filename}")
    except Exception as e:
        print(f"CSV 저장 오류: {e}")

def run_single_sweep(asc_path, comp_name, values, measure_node, ax, title):
    print(f"\n" + "="*60)
    print(f"🔄 [실험] {comp_name} 값 변경 스윕: {values}")
    print(f"{'설정값':<10} | {'Min (V)':<10} | {'Max (V)':<10} | {'Vpp (V)':<10}")
    print("-" * 60)

    colors = plt.cm.viridis(np.linspace(0, 1, len(values)))
    
    # 데이터 저장을 위한 리스트
    collected_data = []
    collected_labels = []
    last_time = None

    for val, color in zip(values, colors):
        # 1. 회로 로드 및 초기화
        circuit = pyltspice.AscEditor(asc_path)
        circuit.set_component_value('V2', '-5')
        circuit.set_component_value('V6', '-5')
        
        # 2. 타겟 부품 값 변경
        circuit.set_component_value(comp_name, val)
        
        # 3. 실행
        sim = pyltspice.SimRunner(simulator=LTSICE_PATH, verbose=False)
        sim.run(circuit)
        
        raw_file = None
        for raw, log in sim:
            raw_file = raw
            break
            
        if raw_file:
            data = pyltspice.RawRead(raw_file)
            time = data.get_trace('time').get_wave()
            vout = data.get_trace(measure_node).get_wave()
            
            # 통계 출력
            v_min = np.min(vout)
            v_max = np.max(vout)
            v_pp = v_max - v_min
            print(f"{val:<10} | {v_min:<10.4f} | {v_max:<10.4f} | {v_pp:<10.4f}")

            # 그래프 그리기
            ax.plot(time * 1000, vout, color=color, label=f'{comp_name}={val}')
            
            # 데이터 수집 (CSV용)
            last_time = time
            collected_data.append(vout)
            collected_labels.append(f"{comp_name}={val}")
        
        sim.file_cleanup()

    # CSV 저장
    if last_time is not None:
        csv_name = f"sweep_{comp_name}_result.csv"
        save_sweep_to_csv(csv_name, last_time, collected_labels, collected_data)

    ax.set_title(title)
    ax.set_xlabel('Time (ms)')
    ax.set_ylabel('Voltage (V)')
    ax.legend(loc='upper right')
    ax.grid(True)


def main_sweep(asc_path):
    # 3개의 실험을 위한 플롯 준비
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10, 15), constrained_layout=True)
    fig.suptitle(f'부품 값 변경에 따른 파형 변화 분석', fontsize=16)

    # 실험 1: 미분기 C1
    run_single_sweep(asc_path, 'C1', ['1n', '10n', '100n'], 'V(N002)', ax1, '실험 1: 미분기 C1 값 변화 (Vout1)')

    # 실험 2: 미분기 R2
    run_single_sweep(asc_path, 'R2', ['1k', '2.5k', '10k'], 'V(N002)', ax2, '실험 2: 미분기 R2 값 변화 (Vout1)')

    # 실험 3: 적분기 C2
    run_single_sweep(asc_path, 'C2', ['0.1n', '1n', '10n'], 'V(N004)', ax3, '실험 3: 적분기 C2 값 변화 (Vout2)')

    print("\n✅ 모든 스윕 분석 완료!")
    plt.show()

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("사용법: python run_sweep.py <asc_file>")
        sys.exit(1)
    main_sweep(sys.argv[1])
