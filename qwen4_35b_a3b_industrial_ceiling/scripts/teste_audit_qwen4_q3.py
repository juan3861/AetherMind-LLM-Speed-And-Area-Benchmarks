import json, os, subprocess, sys

def main():
    p = r"F:\data\proof_qwen4_q3_models.json"
    if not os.path.exists(p) or os.path.getsize(p) == 0:
        print("FALHA: proof ausente")
        return 1
    d = json.load(open(p, encoding="utf-8"))
    comp = [r for r in d.get("results", []) if r.get("status") == "COMPLETED"]
    if len(comp) != 4:
        print("FALHA: esperado 4 perfis completos, achado", len(comp))
        return 1
    res = subprocess.run(["git", "status", "-s"], cwd=r"F:\AetherMind_Speed_Area_Repo", capture_output=True)
    if res.stdout.strip():
        print("FALHA: git dirty")
        return 1
    print("AUDITORIA QWEN4 Q3/IQ3: APROVADA!")
    return 0

if __name__ == "__main__":
    sys.exit(main())
