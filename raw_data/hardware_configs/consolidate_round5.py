# -*- coding: utf-8 -*-
import json, shutil, time
from pathlib import Path

r5_a = json.loads(Path(r"F:\data\proof_qwen4_round5_silicon_ceiling.json").read_text(encoding="utf-8"))
r5_b = json.loads(Path(r"F:\data\proof_qwen4_round5_b13132_vk_surgery.json").read_text(encoding="utf-8"))
r5_c = json.loads(Path(r"F:\data\proof_qwen4_round5c_iqk_quants.json").read_text(encoding="utf-8"))

consolidated = {
    "title": "Round 5 Teto do Silicio — -gr, 12T -ser (6/5/4), ngram-simple, ik_llama Vulkan & b13132 RX580 -ot Tensor Surgery",
    "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    "champion_remains": "T02_v01_12t_mask550_nomtp (14.38 t/s warm avg | 14.00 PT-BR | 13.51 Live-Chat | 0.991s TTFT | 8/8 full experts)",
    "round5_a_cpu_and_ik_vk": r5_a["results"],
    "round5_b_b13132_rx580_ot_surgery": r5_b["results"],
    "round5_c0_12t_ser_nogr": r5_c["results"],
}
out_p = Path(r"F:\AetherMind_Speed_Area_Repo\raw_data\speed_server_mtp_pld\proof_qwen4_round5_consolidated.json")
out_p.write_text(json.dumps(consolidated, indent=2, ensure_ascii=False), encoding="utf-8")
print("WROTE:", out_p, out_p.stat().st_size, "bytes")

for label, arr in [("R5_A/B1-3", r5_a["results"]), ("R5_B4-6", r5_b["results"]), ("R5_C0", r5_c["results"])]:
    print(f"--- {label} ---")
    for x in arr:
        q = x.get("quality") or {}
        print(
            f"  {x['id']:36s} | boot={x.get('boot_ok')} | warmTG={x.get('warm_avg_tg_tps')} "
            f"| conv={x.get('warm_conv_tg_tps')} | live={x.get('live_chat_tg_tps')} "
            f"| PP={x.get('warm_avg_pp_tps')} | TTFT={x.get('warm_avg_ttft_s')} "
            f"| peak={x.get('peak_tg_tps')} | 42.86={q.get('math_exact_42_86')} "
            f"py={q.get('code_has_is_pal')} 0loop={q.get('zero_loops')} | TDR={x.get('tdr')}"
        )

vk_dir = Path(r"E:\ik_llama_clang_vk_build")
if vk_dir.exists():
    shutil.rmtree(vk_dir, ignore_errors=True)
    print("Cleaned temp build:", vk_dir, "exists now:", vk_dir.exists())
print("E:\\ free GiB:", round(shutil.disk_usage("E:\\").free / 1024**3, 2))
print("F:\\ free GiB:", round(shutil.disk_usage("F:\\").free / 1024**3, 2))
