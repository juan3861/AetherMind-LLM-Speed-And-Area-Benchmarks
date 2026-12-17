import json, os, subprocess, sys

def main():
    p = r"F:\data\proof_qwen4_swift_mtp_huihui_q2k.json"
    if not os.path.exists(p) or os.path.getsize(p) == 0:
        print("FALHA: proof ausente")
        return 1
    d = json.load(open(p, encoding="utf-8"))
    comp = [r for r in d.get("results", []) if r.get("status") == "COMPLETED"]
    if len(comp) < 3:
        print("FALHA: menos de 3 perfis completos:", len(comp))
        return 1
    best = max(comp, key=lambda x: x.get("warm_avg_tg_tps", 0))
    if best.get("warm_avg_tg_tps", 0) < 7.0:
        print("FALHA: melhor TG abaixo de 7.0:", best.get("warm_avg_tg_tps"))
        return 1
    res = subprocess.run(["git", "status", "-s"], cwd=r"F:\AetherMind_Speed_Area_Repo", capture_output=True)
    if res.stdout.strip():
        print("FALHA: git dirty")
        return 1
    print(f"AUDITORIA QWEN4 i1-Q2_K: APROVADA! Campeao: {best['id']} @ {best['warm_avg_tg_tps']} t/s")
    return 0

if __name__ == "__main__":
    sys.exit(main())
