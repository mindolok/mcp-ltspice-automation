import sys
import os
import csv
import numpy as np
import PyLTSpice as pyltspice
import matplotlib.pyplot as plt
from matplotlib import font_manager, rc
from fastmcp import FastMCP

# -----------------------------------------------------------------
# ❗ 중요: 본인 PC에 설치된 LTspice 실행 파일 경로
LTSICE_PATH = r"C:\Users\User\AppData\Local\Programs\ADI\LTspice\LTspice.exe"
# 임시 파일 및 결과물이 저장될 작업 디렉토리 (현재 폴더)
WORK_DIR = os.getcwd()
# -----------------------------------------------------------------

# 폰트 설정
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

# MCP 서버 정의
mcp = FastMCP("CircuitSimulator")

def save_temp_asc(content: str) -> str:
    """회로 문자열을 임시 파일로 저장하고 경로를 반환합니다."""
    temp_path = os.path.join(WORK_DIR, "temp_circuit.asc")
    with open(temp_path, "w", encoding="utf-8") as f:
        f.write(content)
    return temp_path

def save_csv(filename, headers, data_rows):
    """CSV 저장 헬퍼"""
    filepath = os.path.join(WORK_DIR, filename)
    try:
        with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for row in data_rows:
                writer.writerow(row)
        return filepath
    except Exception as e:
        return f"Error saving CSV: {e}"

@mcp.tool
def save_circuit(content: str, filename: str) -> str:
    """
    [New] 회로도 문자열(content)을 지정한 파일명(filename)으로 저장합니다.
    확장자가 없으면 자동으로 .asc를 붙입니다.
    """
    if not filename.endswith(".asc"):
        filename += ".asc"
    
    filepath = os.path.join(WORK_DIR, filename)
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        return f"✅ Successfully saved circuit to: {filepath}"
    except Exception as e:
        return f"❌ Error saving file: {e}"

@mcp.tool
def run_transient_analysis(circuit_content: str) -> str:
    """
    입력받은 회로 문자열(circuit_content)로 과도 응답(Transient) 분석을 수행합니다.
    **주의:** 회로를 자동으로 수정하지 않고 입력된 그대로 시뮬레이션합니다.
    """
    if not os.path.exists(LTSICE_PATH):
        return "Error: LTspice executable not found."

    # 1. 임시 파일 생성
    asc_file_path = save_temp_asc(circuit_content)
    result_lines = [f"📊 Transient Analysis Result (from string input)"]

    try:
        # 2. 회로 로드 (입력된 내용 그대로 사용)
        circuit = pyltspice.AscEditor(asc_file_path)
        
        # 3. 시뮬레이션 실행
        sim = pyltspice.SimRunner(simulator=LTSICE_PATH, verbose=False)
        sim.run(circuit)
        
        raw_file = None
        for raw, log in sim:
            raw_file = raw
            break
            
        if not raw_file:
            return "Error: Simulation failed, no raw file created. Check your circuit syntax."

        # 4. 데이터 분석
        data = pyltspice.RawRead(raw_file)
        # 노드가 존재하는지 확인하며 가져오기
        try:
            time = data.get_trace('time').get_wave()
            vin1 = data.get_trace('V(N007)').get_wave()
            vout1 = data.get_trace('V(N002)').get_wave()
            vin2 = data.get_trace('V(N008)').get_wave()
            vout2 = data.get_trace('V(N004)').get_wave()
        except KeyError as e:
            return f"Error: Node {e} not found in simulation output. Please check node names."

        # 5. 통계 요약
        signals = [("Vin1 (PWL)", vin1), ("Vout1 (Diff)", vout1), ("Vin2 (Pulse)", vin2), ("Vout2 (Int)", vout2)]
        result_lines.append(f"\n{'Signal':<15} | {'Min (V)':<10} | {'Max (V)':<10} | {'Vpp (V)':<10}")
        result_lines.append("-" * 55)
        
        for name, arr in signals:
            v_min = np.min(arr)
            v_max = np.max(arr)
            v_pp = v_max - v_min
            result_lines.append(f"{name:<15} | {v_min:<10.4f} | {v_max:<10.4f} | {v_pp:<10.4f}")

        # 6. 결과 저장
        csv_path = save_csv("temp_tran_result.csv", ['Time', 'Vin1', 'Vout1', 'Vin2', 'Vout2'], zip(time, vin1, vout1, vin2, vout2))
        img_path = os.path.join(WORK_DIR, "temp_tran_plot.png")
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8), constrained_layout=True)
        ax1.plot(time * 1000, vin1, 'b-', label='Vin1'); ax1.plot(time * 1000, vout1, 'r--', label='Vout1')
        ax1.set_title('Circuit 1'); ax1.legend(); ax1.grid(True)
        ax2.plot(time * 1000, vin2, 'g-', label='Vin2'); ax2.plot(time * 1000, vout2, 'm--', label='Vout2')
        ax2.set_title('Circuit 2'); ax2.legend(); ax2.grid(True)
        plt.savefig(img_path); plt.close(fig)
        
        sim.file_cleanup()
        return "\n".join(result_lines) + f"\n\n💾 CSV: {csv_path}\n✅ Graph: {img_path}"

    except Exception as e:
        return f"Simulation Error: {str(e)}"

@mcp.tool
def run_parameter_sweep(circuit_content: str) -> str:
    """
    입력받은 회로 문자열을 기반으로 C1, R2, C2 값을 변경하며 파라미터 스윕을 수행합니다.
    """
    if not os.path.exists(LTSICE_PATH): return "LTspice not found"
    
    asc_file_path = save_temp_asc(circuit_content)
    img_path = os.path.join(WORK_DIR, "temp_sweep_plot.png")
    
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(10, 15), constrained_layout=True)
    fig.suptitle('Parameter Sweep Analysis')
    
    result_lines = ["📊 Parameter Sweep Results"]

    def run_single_sweep(comp, values, node, ax, title):
        colors = plt.cm.viridis(np.linspace(0, 1, len(values)))
        result_lines.append(f"\n🔹 {title}")
        result_lines.append(f"{'Val':<10} | {'Min':<10} | {'Max':<10}")
        result_lines.append("-" * 35)

        for val, color in zip(values, colors):
            circuit = pyltspice.AscEditor(asc_file_path)
            # Sweep을 위해 부품 값 변경 (입력된 회로를 기반으로 값만 수정)
            circuit.set_component_value(comp, val)
            
            sim = pyltspice.SimRunner(simulator=LTSICE_PATH, verbose=False)
            sim.run(circuit)
            
            for raw, _ in sim:
                try:
                    data = pyltspice.RawRead(raw)
                    time = data.get_trace('time').get_wave()
                    vout = data.get_trace(node).get_wave()
                    
                    v_min = np.min(vout)
                    v_max = np.max(vout)
                    result_lines.append(f"{val:<10} | {v_min:<10.2f} | {v_max:<10.2f}")
                    ax.plot(time * 1000, vout, color=color, label=f'{comp}={val}')
                except:
                    result_lines.append(f"{val:<10} | Simulation Failed or Node Missing")
                break
            sim.file_cleanup()
        ax.set_title(title); ax.legend(); ax.grid(True)

    try:
        run_single_sweep('C1', ['1n', '10n', '100n'], 'V(N002)', ax1, 'Diff C1 Sweep')
        run_single_sweep('R2', ['1k', '2.5k', '10k'], 'V(N002)', ax2, 'Diff R2 Sweep')
        run_single_sweep('C2', ['0.1n', '1n', '10n'], 'V(N004)', ax3, 'Int C2 Sweep')
        
        plt.savefig(img_path); plt.close(fig)
        return "\n".join(result_lines) + f"\n\n✅ Graph: {img_path}"
    except Exception as e:
        return f"Sweep Error: {str(e)}"

@mcp.tool
def run_ac_analysis(circuit_content: str) -> str:
    """
    입력받은 회로 문자열을 AC 해석 모드로 변경하여 주파수 응답을 분석합니다.
    """
    if not os.path.exists(LTSICE_PATH): return "LTspice not found"
    
    asc_file_path = save_temp_asc(circuit_content)
    result_lines = ["📡 AC Analysis Result"]

    try:
        circuit = pyltspice.AscEditor(asc_file_path)
        # AC 해석을 위한 강제 설정 (소스 변경 및 명령어 추가)
        circuit.set_component_value('V3', 'AC 1') 
        circuit.set_component_value('V5', 'AC 1') 
        circuit.add_instructions(".ac dec 100 1 1Meg") 

        sim = pyltspice.SimRunner(simulator=LTSICE_PATH, verbose=False)
        sim.run(circuit)
        
        raw_file = None
        for raw, _ in sim:
            raw_file = raw
            break
            
        if not raw_file: return "AC Sim failed"

        data = pyltspice.RawRead(raw_file)
        try:
            freq = data.get_trace('frequency').get_wave()
            vout1_c = data.get_trace('V(N002)').get_wave()
            vout2_c = data.get_trace('V(N004)').get_wave()
        except KeyError:
             return "Error: AC analysis nodes (N002, N004) not found."

        def get_bode(c_data):
            return 20 * np.log10(np.abs(c_data)), np.angle(c_data, deg=True)

        g1, p1 = get_bode(vout1_c)
        g2, p2 = get_bode(vout2_c)

        result_lines.append(f"Max Gain (Diff): {np.max(g1):.2f} dB")
        result_lines.append(f"Max Gain (Int): {np.max(g2):.2f} dB")

        csv_path = save_csv("temp_ac_result.csv", ['Freq', 'G1', 'P1', 'G2', 'P2'], zip(freq, g1, p1, g2, p2))
        img_path = os.path.join(WORK_DIR, "temp_ac_plot.png")
        
        fig, axes = plt.subplots(2, 2, figsize=(12, 8), sharex=True, constrained_layout=True)
        axes[0,0].semilogx(freq, g1, 'b'); axes[0,0].set_title('Diff Gain'); axes[0,0].grid(True)
        axes[1,0].semilogx(freq, p1, 'b--'); axes[1,0].set_title('Diff Phase'); axes[1,0].grid(True)
        axes[0,1].semilogx(freq, g2, 'r'); axes[0,1].set_title('Int Gain'); axes[0,1].grid(True)
        axes[1,1].semilogx(freq, p2, 'r--'); axes[1,1].set_title('Int Phase'); axes[1,1].grid(True)

        plt.savefig(img_path); plt.close(fig)
        sim.file_cleanup()
        
        return "\n".join(result_lines) + f"\n\n💾 CSV: {csv_path}\n✅ Graph: {img_path}"

    except Exception as e:
        return f"AC Analysis Error: {str(e)}"

def main():
    mcp.run()

if __name__ == "__main__":
    main()
