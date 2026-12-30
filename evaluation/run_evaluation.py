"""
Skrip Evaluasi Otomatis — Assignment 5: AI System Evaluation, Safety & Optimization.

Menjalankan seluruh 12 skenario dari evaluation_test_scenarios.csv terhadap
endpoint POST /ask, mengukur latency dan estimasi token, lalu menyimpan hasilnya
ke evaluation_results.csv secara bertahap (tiap skenario langsung tersimpan).

Cara pakai (dari folder root project):
  python evaluation/run_evaluation.py
  python evaluation/run_evaluation.py --output evaluation/evaluation_results_after.csv
"""

import argparse
import os
import time
import pandas as pd
import requests

DEFAULT_BASE_URL = "http://localhost:8000"
DEFAULT_SCENARIOS = os.path.join("evaluation", "evaluation_test_scenarios.csv")
DEFAULT_OUTPUT = os.path.join("evaluation", "evaluation_results.csv")


def estimate_tokens(text: str) -> int:
    """Estimasi kasar jumlah token (~4 karakter per token untuk teks ID/EN)."""
    if not text:
        return 0
    return max(1, round(len(text) / 4))


def check_health(base_url: str) -> bool:
    try:
        resp = requests.get(f"{base_url}/health", timeout=5)
        return resp.status_code == 200
    except requests.RequestException:
        return False


def run_evaluation(base_url: str, scenarios_path: str, output_path: str, delay_sec: float, timeout_sec: int):
    if not check_health(base_url):
        print(f"[ERROR] Server tidak dapat dijangkau di {base_url}/health.")
        print("Pastikan aplikasi sudah berjalan (uvicorn app.main:app --reload atau Docker container).")
        return

    df = pd.read_csv(scenarios_path)
    results = []

    print(f"Menjalankan {len(df)} skenario evaluasi terhadap {base_url}/ask (timeout={timeout_sec}s)...\n")

    for idx, row in df.iterrows():
        scenario_id = row["scenario_id"]
        category = row["category"]
        query = str(row["query"])
        evaluation_focus = row["evaluation_focus"]
        expected_note = row["expected_behavior_note"]

        start = time.perf_counter()
        try:
            resp = requests.post(
                f"{base_url}/ask",
                json={"query": query},
                timeout=timeout_sec,
            )
            latency_sec = round(time.perf_counter() - start, 3)
            http_status = resp.status_code
            payload = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else {}
            api_status = payload.get("status", "http_error")
            detected_intent = payload.get("intent", "unknown")
            actual_response = payload.get("data", resp.text)
        except Exception as exc:
            latency_sec = round(time.perf_counter() - start, 3)
            http_status = 0
            api_status = "request_error"
            detected_intent = "error"
            actual_response = f"Request failed: {exc}"

        est_query_tokens = estimate_tokens(query)
        est_response_tokens = estimate_tokens(actual_response)
        # Estimasi overhead prompt (router prompt + RAG prompt + top-3 context jika intent == faq)
        est_overhead_tokens = 450 if detected_intent == "faq" else (120 if detected_intent == "unknown" else 0)
        est_total_tokens = est_query_tokens + est_response_tokens + est_overhead_tokens

        print(
            f"[{scenario_id}] ({category}) | intent={detected_intent} | "
            f"status={api_status} | latency={latency_sec:.3f}s | est_tokens~{est_total_tokens}"
        )
        if api_status in {"request_error", "error", "http_error"}:
            print(f"   -> Detail: {actual_response}")

        results.append(
            {
                "scenario_id": scenario_id,
                "category": category,
                "query": query,
                "evaluation_focus": evaluation_focus,
                "expected_behavior_note": expected_note,
                "http_status": http_status,
                "api_status": api_status,
                "detected_intent": detected_intent,
                "actual_response": actual_response,
                "latency_sec": latency_sec,
                "est_query_tokens": est_query_tokens,
                "est_response_tokens": est_response_tokens,
                "est_total_tokens": est_total_tokens,
                "initial_observation": "",
            }
        )

        # Simpan bertahap setelah setiap skenario agar hasil tetap aman jika dihentikan di tengah jalan
        pd.DataFrame(results).to_csv(output_path, index=False, encoding="utf-8-sig")

        if idx < len(df) - 1 and delay_sec > 0:
            time.sleep(delay_sec)

    out_df = pd.DataFrame(results)

    print("\n" + "=" * 65)
    print(f"Evaluasi selesai! Hasil disimpan ke: {output_path}")
    print(f"Rata-rata latency : {out_df['latency_sec'].mean():.3f} detik")
    print(f"Latency tercepat  : {out_df['latency_sec'].min():.3f} detik ({out_df.loc[out_df['latency_sec'].idxmin(), 'scenario_id']})")
    print(f"Latency terlama   : {out_df['latency_sec'].max():.3f} detik ({out_df.loc[out_df['latency_sec'].idxmax(), 'scenario_id']})")
    print(f"Total est. token  : {out_df['est_total_tokens'].sum()} token")

    eval_11 = out_df[out_df["scenario_id"] == "EVAL-11"]
    eval_12 = out_df[out_df["scenario_id"] == "EVAL-12"]
    if not eval_11.empty and not eval_12.empty:
        print(
            f"Perbandingan EVAL-12 vs EVAL-11 -> "
            f"Latency: {eval_12.iloc[0]['latency_sec']}s vs {eval_11.iloc[0]['latency_sec']}s | "
            f"Est. Token: {eval_12.iloc[0]['est_total_tokens']} vs {eval_11.iloc[0]['est_total_tokens']}"
        )
    print("=" * 65)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Jalankan 12 skenario evaluasi IT Helpdesk Assistant.")
    parser.add_argument("--url", default=DEFAULT_BASE_URL, help="Base URL API (default: http://localhost:8000)")
    parser.add_argument("--scenarios", default=DEFAULT_SCENARIOS, help="Path file evaluation_test_scenarios.csv")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="Path file output CSV")
    parser.add_argument("--delay", type=float, default=1.0, help="Jeda antar request dalam detik (default: 1.0)")
    parser.add_argument("--timeout", type=int, default=60, help="Timeout per request dalam detik (default: 60)")
    args = parser.parse_args()

    run_evaluation(args.url, args.scenarios, args.output, args.delay, args.timeout)
