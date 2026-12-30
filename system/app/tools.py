"""
Modul Tools — fungsi-fungsi "aksi" yang dipanggil router ketika intent
BUKAN pertanyaan informasi/kebijakan, melainkan permintaan spesifik
yang butuh pengecekan data langsung (bukan retrieval semantik).
"""

import pandas as pd

MOCK_TICKETS_PATH = "data/mock_tickets.csv"


def get_ticket_status(ticket_id: str) -> str:
    """
    Mencari status tiket berdasarkan ticket_id pada data mock_tickets.csv.
    Mengembalikan pesan informatif jika ticket_id kosong atau tidak ditemukan.
    """
    if not ticket_id or not ticket_id.strip():
        return (
            "Nomor tiket tidak ditemukan dalam pertanyaan Anda. "
            "Mohon sertakan ID tiket dengan format yang valid (contoh: TICKET-0001)."
        )

    normalized_id = ticket_id.strip().upper()

    try:
        df = pd.read_csv(MOCK_TICKETS_PATH)
    except FileNotFoundError:
        return "Maaf, basis data tiket saat ini tidak dapat diakses."

    match = df[df["ticket_id"].astype(str).str.upper() == normalized_id]

    if match.empty:
        return (
            f"Tiket dengan ID '{normalized_id}' tidak ditemukan dalam sistem. "
            "Pastikan nomor tiket yang Anda masukkan sudah benar."
        )

    row = match.iloc[0]
    return (
        f"Detail Tiket {row['ticket_id']}:\n"
        f"- Karyawan: {row['employee_name']}\n"
        f"- Kategori: {row['category']}\n"
        f"- Subjek: {row['subject']}\n"
        f"- Status: {row['status']}\n"
        f"- Pembaruan Terakhir: {row['last_update']}"
    )
