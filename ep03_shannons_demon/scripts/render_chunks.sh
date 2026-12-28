#!/usr/bin/env bash
# render_chunks.sh —— EP03 长视频画面「分块可续渲」驱动（纯函数式页面：setTime(t) 无跨帧状态，
# 因此任意帧区间可独立渲染后无损拼接）。
#
#   bash scripts/render_chunks.sh                 # 续渲：已完成的块跳过
#   WORKERS=2 CHUNK=1720 bash scripts/render_chunks.sh
#
# 产物：$C/chunks/chunk_NN.mp4 → 拼接成 $C/ep03_visuals.mp4（-c copy，不重编码）
# 内存看门狗：每 30 s 采样 available，低于 MEM_FLOOR_MB 就掐掉当前块并退出（可再次运行续渲）。
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname "$HERE")"                       # ep03_shannons_demon/
WS="$(cd "$ROOT/../.." && pwd)"                 # workspace/
C="$WS/cache/tubeforge/ep03_shannons_demon"
PY="$WS/cache/tubeforge/venv-ep02/bin/python"
RENDER="$ROOT/scripts/render_video.py"

FPS=30
WORKERS="${WORKERS:-2}"
CHUNK="${CHUNK:-1720}"                          # 每块帧数
MEM_FLOOR_MB="${MEM_FLOOR_MB:-1500}"
MEMLOG="$C/logs/render_chunks.mem.log"
LOG="$C/logs/render_chunks.log"

mkdir -p "$C/chunks" "$C/logs"
export ROOT

TOTAL="$($PY - <<'EOF'
import json, os
tl = json.load(open(os.path.join(os.environ["ROOT"], "audio", "timeline.json"), encoding="utf-8"))
print(int(round(float(tl["total"]) * 30)))
EOF
)"
echo "[plan] total_frames=$TOTAL fps=$FPS chunk=$CHUNK workers=$WORKERS mem_floor=${MEM_FLOOR_MB}MB" | tee -a "$LOG"

nb_frames() {  # $1 = mp4 → 帧数（空文件 / 不可读 → 0）
  ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 "$1" 2>/dev/null | head -1 || true
}

# ---- 内存看门狗（后台） -------------------------------------------------
WD_FLAG="$C/logs/.render_chunks.watchdog"
rm -f "$WD_FLAG"
(
  while true; do
    avail=$(free -m | awk '/^Mem:/{print $7}')
    load=$(cut -d' ' -f1 /proc/loadavg)
    echo "$(date +%F\ %T) available=${avail}MB load=${load}" >> "$MEMLOG"
    if [ "${avail:-0}" -lt "$MEM_FLOOR_MB" ]; then
      echo "$(date +%F\ %T) WATCHDOG available=${avail}MB < ${MEM_FLOOR_MB}MB → kill render" | tee -a "$LOG" >> "$MEMLOG"
      touch "$WD_FLAG"
      pkill -f "render_video.py" || true
      exit 0
    fi
    sleep 30
  done
) &
WD_PID=$!
trap 'kill $WD_PID 2>/dev/null || true' EXIT

# ---- 逐块渲染 ----------------------------------------------------------
rc_all=0
k=0
while true; do
  i0=$((k * CHUNK))
  [ "$i0" -ge "$TOTAL" ] && break
  i1=$((i0 + CHUNK)); [ "$i1" -gt "$TOTAL" ] && i1=$TOTAL
  want=$((i1 - i0))
  out="$C/chunks/chunk_$(printf '%02d' "$k").mp4"
  have=0; [ -f "$out" ] && have=$(nb_frames "$out")
  if [ "${have:-0}" = "$want" ]; then
    echo "[skip] chunk $k frames [$i0,$i1) already $have" | tee -a "$LOG"
  else
    t0=$($PY -c "print(repr($i0/$FPS))")
    t1=$($PY -c "print(repr($i1/$FPS))")
    echo "[render] chunk $k frames [$i0,$i1) want=$want have=$have t=[$t0,$t1) workers=$WORKERS" | tee -a "$LOG"
    rm -f "$out" "${out%.mp4}.shard"*.mp4 "${out%.mp4}.concat.txt"
    OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 \
      "$PY" "$RENDER" --segment "$t0" "$t1" --workers "$WORKERS" --out "$out" >> "$LOG" 2>&1
    rc=$?
    have=$(nb_frames "$out")
    echo "[done] chunk $k rc=$rc frames=$have/$want" | tee -a "$LOG"
    if [ -f "$WD_FLAG" ]; then
      echo "[abort] 看门狗掐断（内存低于 ${MEM_FLOOR_MB}MB）→ 修好内存后重跑本脚本即可续渲" | tee -a "$LOG"
      rc_all=42; break
    fi
    if [ "$rc" != 0 ] || [ "${have:-0}" != "$want" ]; then
      echo "[fail] chunk $k 未完成（rc=$rc frames=$have/$want）" | tee -a "$LOG"
      rc_all=1; break
    fi
  fi
  k=$((k + 1))
done

# ---- 拼接（-c copy） ---------------------------------------------------
if [ "$rc_all" = 0 ]; then
  lst="$C/chunks/concat.txt"
  : > "$lst"
  n=0
  while true; do
    i0=$((n * CHUNK)); [ "$i0" -ge "$TOTAL" ] && break
    f="$C/chunks/chunk_$(printf '%02d' "$n").mp4"
    echo "file '$f'" >> "$lst"
    n=$((n + 1))
  done
  echo "[concat] $n 块 → $C/ep03_visuals.mp4" | tee -a "$LOG"
  ffmpeg -y -loglevel error -f concat -safe 0 -i "$lst" -c copy -movflags +faststart "$C/ep03_visuals.mp4" >> "$LOG" 2>&1
  rc=$?
  got=$(nb_frames "$C/ep03_visuals.mp4")
  echo "[concat] rc=$rc frames=$got/$TOTAL" | tee -a "$LOG"
  [ "$rc" = 0 ] && [ "${got:-0}" = "$TOTAL" ] || rc_all=2
fi

echo "[exit] rc=$rc_all" | tee -a "$LOG"
exit $rc_all
