"""Build the LogiX report from actual artifacts; missing runs stay explicitly unmeasured.

Run after the lab steps: python tools/prepare_submission.py
This does not train a model, fabricate metrics, upload files, or mark LMS submission complete.
"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labkit import data


def read(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def number(value):
    return "Chưa đo" if value is None else f"{value:.4f}"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--adapter", default="adapters/n21-lora")
    ap.add_argument("--artifact-url", default="Chưa tải adapter/GGUF lên Drive hoặc Hugging Face")
    args = ap.parse_args()
    results, submission = ROOT / "results", ROOT / "submission"
    results.mkdir(exist_ok=True)
    submission.mkdir(exist_ok=True)

    pool, funnel = data.load_pool()
    tasks = data.load_tasks()
    rows = [r for p in pool if p["contract"] == "tool" for r in data.decision_rows(p)]
    data.assert_no_leak(rows, tasks)
    train_ids = {r["task_id"] for r in rows}
    dev_ids = {t["task_id"] for t in tasks if t["split"] == "dev"}
    profile = {
        "source": "data/tasks.jsonl + data/trajectories.jsonl (starter LogiX synthetic)",
        "pool": funnel,
        "tasks_by_split_contract": dict(Counter(f"{t['split']}/{t['contract']}" for t in tasks)),
        "trajectories_by_contract": dict(Counter(p["contract"] for p in pool)),
        "trained_contract": "tool", "decision_rows": len(rows),
        "train_task_count": len(train_ids), "train_dev_task_overlap": len(train_ids & dev_ids),
    }
    (results / "data_profile.json").write_text(json.dumps(profile, ensure_ascii=False, indent=2), encoding="utf-8")

    audit = read(results / "mask_audit.json")
    meta = read(ROOT / args.adapter / "train_meta.json")
    if meta:
        # Keep small training evidence in git, even though adapter weights are ignored.
        (results / "train_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        meta = read(results / "train_meta.json")
    compare = read(results / "compare.json")
    exported = read(results / "export.json")
    dataset_check = read(results / "dataset_check.json")
    preflight = ""
    if dataset_check:
        preflight = (
            f"Token hóa kiểm tra trước train: {dataset_check['rows']} row, "
            f"độ dài lớn nhất {dataset_check['lengths']['max']} token "
            f"(max_length={dataset_check['max_length']}), "
            f"tỉ lệ token mang loss {dataset_check['supervised_share']:.2%}. "
            "Đây là kiểm tra dữ liệu, chưa phải kết quả training; xem `results/dataset_check.json`."
        )
    if compare and (compare.get("track") == "free" or compare["trained_contract"] != "tool"):
        raise SystemExit("Report builder chỉ dùng cho LogiX train contract tool.")

    mask_text = "Chưa chạy CP1 với tokenizer thật; chưa có bằng chứng về loss mask."
    if audit:
        if audit["mode"] != "decision":
            raise SystemExit("Chạy lại CP1 mode decision trước khi tạo báo cáo.")
        mask_text = (
            f"Audit task {audit['task_id']}, decision {audit['step']}: "
            f"{audit['n_supervised']}/{audit['n_tokens']} token mang loss. "
            f"Prefix inference khớp training: {audit['prompt_alignment_ok']}. "
            "Chỉ quyết định assistant cuối và token kết thúc được giám sát; system, user, "
            "lịch sử và tool result là context. Tool result do môi trường trả về; giám sát cả nội dung này "
            "có thể khuyến khích model tự bịa observation."
        )
        audit_path = submission / "mask_audit.md"
        if audit_path.exists():
            text = audit_path.read_text(encoding="utf-8")
            if "<!-- auto -->" in text:
                text = "\n".join(line for line in text.splitlines() if "<!-- auto -->" not in line)
                marker = "## Nhận xét của bạn"
                notes = (
                    "Loss chỉ áp dụng cho quyết định assistant cuối cùng cùng token kết thúc; "
                    "các lượt trước chỉ cung cấp ngữ cảnh. "
                    "Tool result bị loại vì đây là observation của môi trường, không phải nội dung model cần sinh. "
                    "Mode everything tính loss cả prompt và observation, nên không phù hợp để train contract này. "
                    "Tách một row cho mỗi quyết định giúp prefix lúc inference khớp text training; "
                    "render cả trajectory làm các quyết định giữa có prefix khác."
                )
                text = text.split(marker)[0] + marker + "\n\n" + notes + "\n"
                audit_path.write_text(text, encoding="utf-8")

    cfg = meta["config"] if meta else None
    train_text = "Chưa train; chưa có adapter, loss log hoặc thời gian train để báo cáo."
    if meta:
        train_text = (
            f"Config thực chạy: r={cfg['r']}, α={cfg['alpha']}, target={cfg['target_modules']}, "
            f"lr={cfg['lr']}, epochs={cfg['epochs']}, seed={cfg['seed']}, "
            f"effective batch={cfg['effective_batch']}, max length={cfg['max_length']}. "
            f"Train {meta['dataset']['rows']} row trong {meta['wall_s'] / 60:.2f} phút; "
            f"{meta['trainable_params']:,} tham số được cập nhật. "
            "Loss chỉ phản ánh việc dự đoán token trên dữ liệu train; kết luận chất lượng phải dựa trên dev."
        )
    table = "Chưa chạy CP3; chưa kết luận fine-tune có thắng base hay gây regression."
    if compare:
        ad = read(results / "adapted-tool-zero.json")
        base = read(results / f"base-tool-{compare['best_base_prompt']}.json")
        if not ad or not base:
            raise SystemExit("Thiếu JSON run gốc của phép so sánh.")
        assert base["task_ids"] == ad["task_ids"] and base["k"] == ad["k"] == compare["k"]
        reg = compare["regression"]
        delta = compare["pass_k"]["adapted"] - compare["pass_k"]["base_best"]
        outcome = "cao hơn" if delta > 0 else "thấp hơn" if delta < 0 else "bằng"
        table = (
            f"Cùng {ad['n_tasks']} dev task IDs, k={compare['k']}, temperature={ad['temperature']}. "
            f"Adapter origin={ad.get('adapter_origin', 'không ghi')}; label={ad['label']}; evaluation=live.\n\n"
            "| Run | Prompt | pass^k | Tokens / solved |\n|---|---|---|---|\n"
            f"| Base tốt nhất | {compare['best_base_prompt']} | {number(compare['pass_k']['base_best'])} (≈ {compare['pass_k']['base_best']:.2f}) | {compare['tokens_per_solved']['base_best']} |\n"
            f"| Adapted | zero | {number(compare['pass_k']['adapted'])} (≈ {compare['pass_k']['adapted']:.2f}) | {compare['tokens_per_solved']['adapted']} |\n"
            f"| SQL regression | few → few | {number(reg['base'])} → {number(reg['adapted'])} | — |\n\n"
            f"Trên slice đã đo, adapted có pass^k {outcome} base tốt nhất; "
            f"SQL regression Δ={reg['delta']:+.4f}. "
            "pass^k yêu cầu cả k lượt PASS; tokens/solved tính mọi token, kể cả lượt thất bại. "
            "None nghĩa là không có lượt PASS, không phải chi phí bằng không. "
            "Các kết quả này chưa chứng minh ý nghĩa thống kê hoặc khả năng tổng quát ngoài dev."
        )
    export_text = "Chưa chạy CP4; chưa tạo GGUF và chưa đo ảnh hưởng của export/quantization."
    if exported:
        export_text = "| File | MB | pass^k |\n|---|---|---|\n" + "\n".join(
            f"| {f['file']} | {f['size_mb']} | {number(f['pass_k'])} |" for f in exported["files"]
        )
        export_text += (
            f"\n\nGGUF mang chat template: {exported['template_in_gguf']}; "
            f"cùng task IDs: {exported['same_task_ids']}. "
            "Đối chiếu từng dòng với HF trên cùng slice; sampling và backend khác nhau cũng có thể gây chênh lệch."
        )
    machine = meta["device"]["note"] if meta else "Chuẩn bị trên Windows CPU; dự kiến chạy thực nghiệm trên Colab T4"
    report = f"""# LAB 21 · Báo cáo

Thành viên: Nguyễn Quỳnh Trang · MSSV: 2A202603477 · Lớp: L3A · xem `TEAM.md`.
Đường: LogiX · Model: {cfg['model_id'] if cfg else 'Qwen/Qwen3-0.6B'} · Máy: {machine}.
Repo: K5-L3A-Track3-Day21-NguyenQuynhTrang-2A202603477-LoRASFT.
Link adapter / GGUF: {args.artifact_url}.
Công cụ AI đã dùng: OpenAI Codex (hỗ trợ code, kiểm tra pipeline và tổng hợp báo cáo từ artifact).

## 1 · Mask audit
{mask_text}

## 2 · Dữ liệu và train
Nguồn là dữ liệu synthetic LogiX của starter, không bổ sung dữ liệu ngoài. Pipeline lọc verdict PASS: {funnel['read']} → {funnel['after_verdict_filter']} → khử trùng còn {funnel['after_dedupe']} trajectory cho cả hai contract.
Contract tool tạo {len(rows)} decision row từ {len(train_ids)} task; overlap task train–dev = {profile['train_dev_task_overlap']}. Split theo task_id trước khi dùng row, không chia ngẫu nhiên các quyết định cùng task. Bằng chứng: `results/data_profile.json`.
{preflight}

{train_text}

## 3 · Base vs adapted và regression
{table}

## 4 · Export
{export_text}

## 5 · Giới hạn và trạng thái
Chỉ đo dữ liệu synthetic và một cấu hình; dev dùng để chọn prompt base nên không thay thế test độc lập. pass^k từ sampling phụ thuộc k, seed và số task. Không suy ra kết quả CP3 từ loss hoặc từ test harness. Các mục ghi “chưa” là chưa có artifact thực nghiệm; không được coi là hoàn thành. Link tải weights phải được cập nhật trước khi nộp; mỗi cá nhân tự nộp repo lên LMS.
"""
    (submission / "REPORT.md").write_text(report, encoding="utf-8")
    print("Đã ghi data_profile.json, REPORT.md và hoàn thiện nhận xét CP1 nếu có audit thật.")


if __name__ == "__main__":
    main()
