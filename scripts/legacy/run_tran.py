import sys
import os
import csv
import numpy as np
import PyLTSpice as pyltspice

# ▼▼▼▼▼▼▼▼▼▼▼▼▼▼ 폰트 설정 (한글 깨짐 방지) ▼▼▼▼▼▼▼▼▼▼▼▼▼▼
import matplotlib.pyplot as plt
from matplotlib import font_manager, rc

# 윈도우(Windows) 사용자의 경우 '맑은 고딕' 설정
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False
# ▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲▲

# -----------------------------------------------------------------
# ❗ 중요: 본인 PC에 설치된 LTspice 실행 파일 경로를 지정하세요.
LTSICE_PATH = r"C:\Users\User\AppData\Local\Programs\ADI\LTspice\LTspice.exe"
# -----------------------------------------------------------------


def save_and_print_data(asc_path, time, vin1, vout1, vin2, vout2):
    """
    시뮬레이션 결과를 분석하여 콘솔에 요약하고, CSV 파일로 저장합니다.
    """
    print("\n" + "="*50)
    print(f"📊 시뮬레이션 데이터 분석 결과: {os.path.basename(asc_path)}")
    print("="*50)

    signals = [
        ("Vin1 (PWL)", vin1),
        ("Vout1 (Diff)", vout1),
        ("Vin2 (Pulse)", vin2),
        ("Vout2 (Int)", vout2)
    ]

    print(f"{'신호 이름':<15} | {'Min (V)':<10} | {'Max (V)':<10} | {'Vpp (V)':<10}")
    print("-" * 55)

    for name, data in signals:
        v_min = np.min(data)
        v_max = np.max(data)
        v_pp = v_max - v_min
        print(f"{name:<15} | {v_min:<10.4f} | {v_max:<10.4f} | {v_pp:<10.4f}")
    
    print("="*50)

    csv_filename = os.path.splitext(asc_path)[0] + "_result.csv"
    try:
        with open(csv_filename, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(['Time(s)', 'Vin1(V)', 'Vout1(V)', 'Vin2(V)', 'Vout2(V)'])
            for t, v1, vo1, v2, vo2 in zip(time, vin1, vout1, vin2, vout2):
                writer.writerow([t, v1, vo1, v2, vo2])
        print(f"\n💾 전체 데이터가 저장되었습니다: {csv_filename}")
        
    except Exception as e:
        print(f"CSV 저장 중 오류 발생: {e}")


def run_and_plot_pylt(asc_file_path):
    # 0. LTspice 경로 확인
    if not os.path.exists(LTSICE_PATH):
        print(f"LTspice 실행 파일을 찾을 수 없습니다: {LTSICE_PATH}")
        return

    # 1. .asc 파일 파싱
    print(f"pyltspice AscEditor로 '{asc_file_path}' 파일을 읽습니다...")
    try:
        circuit = pyltspice.AscEditor(asc_file_path)
    except Exception as e:
        print(f".asc 파일 파싱 중 오류 발생: {e}")
        return

    # 2. 회로 수정 (Op-Amp 교체 없이 전압만 수정)
    print("Python 객체 내에서 회로를 수정합니다...")
    try:
        # V2와 V6가 +5V로 되어 있어 오류가 발생했었습니다.
        # 이를 -5V로 수정하여 Op-Amp에 정상적인 전원을 공급합니다.
        circuit.set_component_value('V2', '-5')
        circuit.set_component_value('V6', '-5')
        
        # ⚠️ Op-Amp 교체 코드 삭제됨 (AttributeError 해결)
        # 원래 회로에 있는 OP727을 그대로 사용합니다. 전압만 맞으면 정상 작동합니다.
        
        print("회로 수정 완료 (V2, V6 값을 -5V로 변경)")

    except Exception as e:
        print(f"회로 수정 중 오류: {e}")
        return

    # 3. 시뮬레이션 실행
    print(f"LTspice를 백그라운드에서 실행합니다...")
    sim_runner = None 
    raw_file = None

    try:
        sim_runner = pyltspice.SimRunner(simulator=LTSICE_PATH, verbose=True)
        sim_runner.run(circuit)
        
        for raw, log in sim_runner:
            raw_file = raw
            break 

        if raw_file is None:
            print("결과 파일을 찾을 수 없습니다.")
            return
            
    except Exception as e:
        print(f"시뮬레이션 실행 중 오류: {e}")
        if sim_runner: sim_runner.file_cleanup()
        return

    # 4. 결과 데이터 로드
    try:
        data_reader = pyltspice.RawRead(raw_file)
        
        time = data_reader.get_trace('time').get_wave()
        vin1 = data_reader.get_trace('V(N007)').get_wave()
        vout1 = data_reader.get_trace('V(N002)').get_wave()
        vin2 = data_reader.get_trace('V(N008)').get_wave()
        vout2 = data_reader.get_trace('V(N004)').get_wave()
        
    except Exception as e:
        print(f"데이터 로드 중 오류: {e}")
        sim_runner.file_cleanup()
        return

    # 5. 텍스트 데이터 출력 및 저장
    save_and_print_data(asc_file_path, time, vin1, vout1, vin2, vout2)

    # 6. 결과 플로팅
    plot_results(time, vin1, vout1, vin2, vout2)
    
    # 7. 정리
    sim_runner.file_cleanup()
    print("임시 파일 정리 완료.")


def plot_results(time, vin1, vout1, vin2, vout2):
    print("그래프를 생성합니다.")

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), constrained_layout=True)
    fig.suptitle('pyltspice 시뮬레이션 결과', fontsize=16)

    # 서브플롯 1
    ax1.plot(time * 1000, vin1, 'b-', label='V(N007) - Vin1 (PWL)')
    ax1.plot(time * 1000, vout1, 'r--', label='V(N002) - Vout1 (Diff)')
    ax1.set_title('회로 1: 미분기 (Differentiator)')
    ax1.set_xlabel('Time (ms)')
    ax1.set_ylabel('Voltage (V)')
    ax1.legend()
    ax1.grid(True)

    # 서브플롯 2
    ax2.plot(time * 1000, vin2, 'g-', label='V(N008) - Vin2 (Pulse)')
    ax2.plot(time * 1000, vout2, 'm--', label='V(N004) - Vout2 (Int)')
    ax2.set_title('회로 2: 적분기 (Integrator)')
    ax2.set_xlabel('Time (ms)')
    ax2.set_ylabel('Voltage (V)')
    ax2.legend()
    ax2.grid(True)

    plt.show()


def main():
    if len(sys.argv) != 2:
        print("사용법: python run_spice.py <ltspice_asc_file>")
        sys.exit(1)

    asc_file_path = sys.argv[1]
    run_and_plot_pylt(asc_file_path)

if __name__ == "__main__":
    try:
        import PyLTSpice
        import matplotlib
        import numpy
    except ImportError as e:
        print(f"필수 라이브러리 없음: {e}")
        sys.exit(1)
        
    main()
