#!/usr/bin/env bash
# Isi kunci sambungan dashboard konten. Dijalankan Pemilik sendiri di server:
#   sudo bash isi-kunci.sh [berkas]        (bawaan: /opt/konten/rahasia.env)
# Nilai diketik tersembunyi, tidak lewat argumen, dan tidak ditampilkan. Baris layanan lain tidak diubah.
set -euo pipefail
set +x
umask 077

BERKAS="${1:-/opt/konten/rahasia.env}"
TOKEN='^[A-Za-z0-9._~+/=|-]+$'
NAMA=()
BARIS=()
SEMENTARA=''

bersihkan() {
  if [ -n "$SEMENTARA" ]; then rm -f "$SEMENTARA"; fi
}
trap bersihkan EXIT

gagal() {
  printf '%s\n' "$1" >&2
  exit 1
}

# tanya VARIABEL "Label" pola panjang_min panjang_maks [bawaan]
tanya() {
  local nama="$1" label="$2" pola="$3" minimum="$4" maks="$5" bawaan="${6:-}" nilai=''
  printf '%s: ' "$label" >&2
  IFS= read -rs nilai || [ -n "$nilai" ] || gagal $'\nMasukan terputus. Tidak ada yang diubah.'
  printf '\n' >&2
  nilai="${nilai#"${nilai%%[![:space:]]*}"}"
  nilai="${nilai%"${nilai##*[![:space:]]}"}"
  [ -n "$nilai" ] || nilai="$bawaan"
  if [ "${#nilai}" -lt "$minimum" ] || [ "${#nilai}" -gt "$maks" ] || ! [[ $nilai =~ $pola ]]; then
    gagal "$label: bentuknya tidak sesuai. Tidak ada yang diubah."
  fi
  NAMA+=("$nama")
  BARIS+=("$nama='$nilai'")
}

tanya_layanan() {
  case "$1" in
    r2)
      tanya KONTEN_R2_ID_AKUN 'ID akun Cloudflare (32 huruf/angka)' '^[0-9a-f]{32}$' 32 32
      tanya KONTEN_R2_BUCKET 'Nama bucket (kosong = jagomat-konten)' '^[a-z0-9][a-z0-9-]*[a-z0-9]$' 3 63 jagomat-konten
      tanya KONTEN_R2_ID_KUNCI 'Access Key ID' '^[A-Za-z0-9]+$' 10 128
      tanya KONTEN_R2_RAHASIA 'Secret Access Key' "$TOKEN" 16 200
      ;;
    youtube)
      tanya KONTEN_YT_KUNCI 'Kunci API YouTube' '^[A-Za-z0-9_-]+$' 20 200
      tanya KONTEN_YT_KANAL 'Kanal (@nama atau ID UC...)' '^(@[A-Za-z0-9._-]{3,60}|UC[A-Za-z0-9_-]{22})$' 4 61
      ;;
    instagram)
      tanya KONTEN_IG_TOKEN 'Token Instagram' "$TOKEN" 20 1000
      ;;
    tiktok)
      tanya KONTEN_TT_KUNCI 'Client key TikTok' '^[A-Za-z0-9]+$' 8 64
      tanya KONTEN_TT_RAHASIA 'Client secret TikTok' "$TOKEN" 16 200
      ;;
    analitik)
      tanya KONTEN_YA_ID 'Client ID Google (....apps.googleusercontent.com)' '^[0-9]{6,20}-[a-z0-9]{10,64}\.apps\.googleusercontent\.com$' 40 120
      tanya KONTEN_YA_RAHASIA 'Client secret Google' "$TOKEN" 16 200
      ;;
    meta)
      tanya KONTEN_META_TOKEN 'Token Meta (ads_read)' "$TOKEN" 20 1000
      tanya KONTEN_META_AKUN 'ID akun iklan (act_angka)' '^act_[0-9]{1,20}$' 5 24
      ;;
    *)
      gagal 'Layanan tidak dikenal. Pilih r2, youtube, analitik, instagram, tiktok, atau meta.'
      ;;
  esac
}

# Baris lama tanpa variabel yang baru diisi.
baris_lain() {
  local baris nama buang
  while IFS= read -r baris || [ -n "$baris" ]; do
    buang=0
    for nama in "${NAMA[@]}"; do
      if [[ $baris =~ ^[[:space:]]*(export[[:space:]]+)?$nama[[:space:]]*= ]]; then buang=1; fi
    done
    if [ "$buang" -eq 0 ]; then printf '%s\n' "$baris"; fi
  done < "$BERKAS"
}

tulis() {
  local folder
  folder="$(dirname "$BERKAS")"
  [ -d "$folder" ] || gagal "Folder $folder tidak ada."
  if [ -e "$BERKAS" ] && [ ! -r "$BERKAS" ]; then gagal "$BERKAS tidak bisa dibaca. Jalankan dengan sudo."; fi
  SEMENTARA="$(mktemp "$folder/.rahasia.XXXXXX")"
  {
    if [ -f "$BERKAS" ]; then baris_lain; fi
    printf '%s\n' "${BARIS[@]}"
  } > "$SEMENTARA"
  chmod 600 "$SEMENTARA"
  mv -f "$SEMENTARA" "$BERKAS"
  SEMENTARA=''
  printf '\nTersimpan di %s (mode 600). Agar dipakai, muat ulang container:\n  cd %s && sudo docker compose up -d\n' "$BERKAS" "$folder"
}

printf 'Layanan (r2, youtube, analitik, instagram, tiktok, meta): ' >&2
IFS= read -r layanan || gagal 'Masukan terputus.'
tanya_layanan "$layanan"
tulis
if [ "$layanan" = tiktok ]; then
  printf 'Sesudah itu beri izin akun TikTok:\n  sudo docker compose exec konten python3 kelola.py tiktok\n'
fi
if [ "$layanan" = analitik ]; then
  printf 'Sesudah itu beri izin kanal YouTube:\n  sudo docker compose exec konten python3 kelola.py youtube\n'
fi
