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

def save_ac_to_csv(filename, freq, gain1, phase1, gain2, phase2):
    try:
        with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(['Frequency(Hz)', 'Diff_Gain(dB)', 'Diff_Phase(deg)', 'Int_Gain(dB)', 'Int_Phase(deg)'])
            for row in zip(freq, gain1, phase1, gain2, phase2):
                writer.writerow(row)
        print(f"\n💾 AC 분석 데이터 저장 완료: {filename}")
    except Exception as e:
        print(f"CSV 저장 오류: {e}")

def run_ac_analysis(asc_path):
    print(f"📡 주파수 응답(AC) 분석 시작: {asc_path}")

    # 1. 회로 로드 및 수정
    circuit = pyltspice.AscEditor(asc_path)
    circuit.set_component_value('V2', '-5')
    circuit.set_component_value('V6', '-5')
    circuit.set_component_value('V3', 'AC 1')
    circuit.set_component_value('V5', 'AC 1')
    circuit.add_instructions(".ac dec 100 1 1Meg")

    # 2. 실행
    print("LTspice 실행 중 (AC Analysis)...")
    sim = pyltspice.SimRunner(simulator=LTSICE_PATH, verbose=True)
    sim.run(circuit)
    
    raw_file = None
    for raw, log in sim:
        raw_file = raw
        break
    
    if raw_file is None: return

    # 3. 데이터 로드 및 계산
    data = pyltspice.RawRead(raw_file)
    freq = data.get_trace('frequency').get_wave()
    
    vout1_c = data.get_trace('V(N002)').get_wave()
    vout2_c = data.get_trace('V(N004)').get_wave()
    
    def calc_bode(complex_data):
        gain = 20 * np.log10(np.abs(complex_data))
        phase = np.angle(complex_data, deg=True)
        return gain, phase

    gain1, phase1 = calc_bode(vout1_c)
    gain2, phase2 = calc_bode(vout2_c)

    # 4. 텍스트 분석 결과 출력
    print("\n" + "="*50)
    print("📊 주파수 응답 요약")
    print("-" * 50)
    
    # 미분기 Max Gain
    max_g1_idx = np.argmax(gain1)
    print(f"미분기 (Diff) | Max Gain: {gain1[max_g1_idx]:.2f} dB (@ {freq[max_g1_idx]:.1f} Hz)")
    
    # 적분기 Max Gain
    max_g2_idx = np.argmax(gain2)
    print(f"적분기 (Int)  | Max Gain: {gain2[max_g2_idx]:.2f} dB (@ {freq[max_g2_idx]:.1f} Hz)")
    print("="*50)

    # 5. CSV 저장
    csv_name = "ac_analysis_result.csv"
    save_ac_to_csv(csv_name, freq, gain1, phase1, gain2, phase2)

    # 6. 플로팅
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), sharex=True, constrained_layout=True)
    fig.suptitle('주파수 응답 분석 (Frequency Response)', fontsize=16)

    # 미분기
    axes[0, 0].semilogx(freq, gain1, 'b-', linewidth=2)
    axes[0, 0].set_title('미분기: 이득 (Gain)')
    axes[0, 0].set_ylabel('Magnitude (dB)')
    axes[0, 0].grid(True, which="both", ls="-", alpha=0.6)
    
    axes[1, 0].semilogx(freq, phase1, 'b--', linewidth=2)
    axes[1, 0].set_title('미분기: 위상 (Phase)')
    axes[1, 0].set_ylabel('Phase (deg)')
    axes[1, 0].set_xlabel('Frequency (Hz)')
    axes[1, 0].grid(True, which="both", ls="-", alpha=0.6)

    # 적분기
    axes[0, 1].semilogx(freq, gain2, 'r-', linewidth=2)
    axes[0, 1].set_title('적분기: 이득 (Gain)')
    axes[0, 1].set_ylabel('Magnitude (dB)')
    axes[0, 1].grid(True, which="both", ls="-", alpha=0.6)

    axes[1, 1].semilogx(freq, phase2, 'r--', linewidth=2)
    axes[1, 1].set_title('적분기: 위상 (Phase)')
    axes[1, 1].set_ylabel('Phase (deg)')
    axes[1, 1].set_xlabel('Frequency (Hz)')
    axes[1, 1].grid(True, which="both", ls="-", alpha=0.6)

    sim.file_cleanup()
    plt.show()

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("사용법: python run_ac.py <asc_file>")
        sys.exit(1)
    run_ac_analysis(sys.argv[1])
