import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.patches as patches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml
from PIL import Image

try:
    from src import experiments as exp_module
except ImportError:
    import experiments as exp_module


def load_config(config_path: str = "config/config.yaml") -> dict:
    with open(config_path, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def _align_to_reference(
    reference: np.ndarray,
    processed: np.ndarray,
    align_reference: bool,
    interpolation: str,
) -> np.ndarray:
    if not align_reference or processed.shape[:2] == reference.shape[:2]:
        return processed
    ref_height, ref_width = reference.shape[:2]
    return np.asarray(
        Image.fromarray(processed).resize(
            (ref_width, ref_height),
            resample=exp_module._get_resampling(interpolation),
        ),
        dtype=np.uint8,
    )


def _score_crop_window(
    gray: np.ndarray,
    grad_mag: np.ndarray,
    smooth_thresh: float,
    y: int,
    x: int,
    size: int,
) -> float:
    patch_gray = gray[y : y + size, x : x + size]
    patch_grad = grad_mag[y : y + size, x : x + size]
    smooth_mask = patch_grad <= smooth_thresh
    smooth_frac = float(np.mean(smooth_mask))
    if smooth_frac < 0.25 or smooth_frac > 0.80:
        return 0.0
    smooth_std = float(np.std(patch_gray[smooth_mask]))
    edge_strength = float(np.percentile(patch_grad, 90))
    balance = min(smooth_frac, 1.0 - smooth_frac)
    return edge_strength * smooth_std * balance


def _find_crop_box(image: np.ndarray, crop_size: int) -> tuple[int, int, int, int, float]:
    height, width = image.shape[:2]
    size = min(crop_size, height, width)

    gray = image.mean(axis=2)
    gy, gx = np.gradient(gray)
    grad_mag = np.hypot(gx, gy)
    smooth_thresh = float(np.percentile(grad_mag, 60))

    margin_y = max(0, (height - size) // 8)
    margin_x = max(0, (width - size) // 8)
    y_min = margin_y
    y_max = max(y_min, height - size - margin_y)
    x_min = margin_x
    x_max = max(x_min, width - size - margin_x)

    step = max(8, size // 8)
    best_score = -1.0
    best_yx = ((height - size) // 2, (width - size) // 2)

    for y in range(y_min, y_max + 1, step):
        for x in range(x_min, x_max + 1, step):
            score = _score_crop_window(gray, grad_mag, smooth_thresh, y, x, size)
            if score > best_score:
                best_score = score
                best_yx = (y, x)

    y0, x0 = best_yx
    return x0, y0, size, size, best_score


def _select_sample_image(config: dict) -> tuple[Path, str]:
    raw_dir = Path(config["paths"]["raw_dir"])
    ids_csv = Path(config["paths"]["data_ids_csv"])
    df_ids = pd.read_csv(ids_csv)

    preferred_classes = [
        cls for cls in ("glass", "plastic") if cls in set(df_ids["class"].astype(str))
    ]
    subset = (
        df_ids[df_ids["class"].isin(preferred_classes)]
        if preferred_classes
        else df_ids
    ).sort_values("id")

    rng = np.random.default_rng(int(config["project"]["seed"]))
    sampled_rows = []
    for _, group in subset.groupby("class", sort=True):
        take = min(6, len(group))
        indices = rng.choice(len(group), size=take, replace=False)
        sampled_rows.append(group.iloc[sorted(indices)])
    candidates_df = pd.concat(sampled_rows, ignore_index=True)

    color_space = str(config["pipeline"]["color_space"])
    crop_size = int(config["experiments"]["artifact_crop_size"])

    best_score = -1.0
    best_path: Path | None = None
    best_class = ""

    for row in candidates_df.itertuples(index=False):
        class_name = str(getattr(row, "class") if hasattr(row, "class") else row._2)
        img_path = raw_dir / class_name / str(row.filename)
        if not img_path.exists():
            raise FileNotFoundError(
                f"Image not found: {img_path}. Run 'python src/download_data.py' first."
            )
        img = exp_module._load_reference_image(img_path, color_space=color_space)
        _, _, _, _, score = _find_crop_box(img, crop_size)
        if score > best_score:
            best_score = score
            best_path = img_path
            best_class = class_name

    if best_path is None:
        raise RuntimeError(f"No sample images found in {ids_csv}.")
    return best_path, best_class


def plot_tradeoff_curves(
    results_csv: Path,
    output_dir: Path,
    config: dict | None = None,
) -> Path:
    if config is None:
        config = load_config()

    df = pd.read_csv(results_csv)
    output_dir.mkdir(parents=True, exist_ok=True)
    dpi = int(config["format_comparison"]["print_dpi"])

    panels_meta = [
        ("short_side", "Variasi Resolusi Sisi Pendek", lambda v: f"{int(v)} px"),
        ("jpeg_quality", "Variasi Kualitas JPEG", lambda v: f"q={int(v)}"),
        ("color_levels", "Variasi Kuantisasi Warna", lambda v: f"{int(v)} lvl"),
    ]

    fig, axes = plt.subplots(1, 3, figsize=(15.5, 5.0), dpi=dpi)
    psnr_color = "#1f77b4"
    ssim_color = "#d62728"

    legend_handles = []
    legend_labels = []

    for idx, (ax1, (param_key, title, fmt_fn)) in enumerate(zip(axes, panels_meta)):
        sub = df[df["parameter"] == param_key].sort_values("avg_size_kb")
        if sub.empty:
            continue

        ax2 = ax1.twinx()

        x_vals = sub["avg_size_kb"].to_numpy(dtype=float)
        psnr_vals = sub["avg_psnr_db"].to_numpy(dtype=float)
        ssim_vals = sub["avg_ssim"].to_numpy(dtype=float)
        levels = sub["level"].to_numpy()

        line1 = ax1.plot(
            x_vals,
            psnr_vals,
            color=psnr_color,
            marker="o",
            linewidth=2.0,
            markersize=7,
            label="PSNR Rata-rata (dB)",
            zorder=4,
        )
        line2 = ax2.plot(
            x_vals,
            ssim_vals,
            color=ssim_color,
            linestyle="--",
            marker="s",
            linewidth=2.0,
            markersize=6.5,
            label="SSIM Rata-rata",
            zorder=3,
        )

        if idx == 0:
            legend_handles = line1 + line2
            legend_labels = [h.get_label() for h in legend_handles]

        for pt_idx, (x_val, p_val, lvl) in enumerate(zip(x_vals, psnr_vals, levels)):
            if pt_idx == 0:
                offset = (6, -17)
                ha = "left"
            elif pt_idx == len(x_vals) - 1:
                offset = (-6, -17)
                ha = "right"
            else:
                offset = (8, -16) if psnr_vals[-1] >= psnr_vals[0] else (-8, -17)
                ha = "left" if psnr_vals[-1] >= psnr_vals[0] else "right"

            ax1.annotate(
                fmt_fn(lvl),
                xy=(x_val, p_val),
                xytext=offset,
                textcoords="offset points",
                ha=ha,
                fontsize=8.5,
                fontweight="bold",
                color="#1a1a1a",
                bbox={
                    "boxstyle": "round,pad=0.2",
                    "facecolor": "white",
                    "edgecolor": "#cccccc",
                    "alpha": 0.92,
                },
                zorder=6,
            )

        ax1.set_title(title, fontsize=10.5, fontweight="bold", pad=10)
        ax1.set_xlabel("Ukuran Berkas Rata-rata (KB)", fontsize=9.5)
        ax1.set_ylabel("PSNR Rata-rata (dB)", fontsize=9.5, color=psnr_color)
        ax2.set_ylabel("SSIM Rata-rata", fontsize=9.5, color=ssim_color)

        ax1.tick_params(axis="y", labelcolor=psnr_color, labelsize=8.5)
        ax2.tick_params(axis="y", labelcolor=ssim_color, labelsize=8.5)
        ax1.tick_params(axis="x", labelsize=8.5)

        ax1.grid(True, linestyle="--", linewidth=0.6, alpha=0.45)

        p_min, p_max = float(psnr_vals.min()), float(psnr_vals.max())
        p_span = max(p_max - p_min, 2.0)
        ax1.set_ylim(p_min - 0.30 * p_span, p_max + 0.32 * p_span)

        s_min, s_max = float(ssim_vals.min()), float(ssim_vals.max())
        s_span = max(s_max - s_min, 0.03)
        ax2.set_ylim(max(0.0, s_min - 0.42 * s_span), min(1.01, s_max + 0.22 * s_span))

        ax1.margins(x=0.18)

    fig.suptitle(
        "Kurva Trade-off Efisiensi Penyimpanan dan Kualitas Visual (Eksperimen 3x3 OFAT)",
        fontsize=12.5,
        fontweight="bold",
        y=0.99,
    )
    if legend_handles:
        fig.legend(
            legend_handles,
            legend_labels,
            loc="upper center",
            ncol=2,
            bbox_to_anchor=(0.5, 0.92),
            fontsize=9.5,
            frameon=True,
            facecolor="white",
            edgecolor="#cccccc",
        )

    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.85))

    output_path = output_dir / "tradeoff_curve.png"
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return output_path


def visualize_artifacts(
    sample_paths: dict[str, Path],
    output_dir: Path,
    config: dict | None = None,
) -> Path:
    if config is None:
        config = load_config()

    if not sample_paths:
        raise ValueError("sample_paths must contain at least one reference image path.")

    ref_path = sample_paths.get("reference") or next(iter(sample_paths.values()))
    output_dir.mkdir(parents=True, exist_ok=True)

    pipe_cfg = config["pipeline"]
    exp_cfg = config["experiments"]
    base = exp_cfg["baseline"]

    base_short = int(base["short_side"])
    base_jpeg = int(base["jpeg_quality"])
    base_color = int(base["color_levels"])

    min_jpeg = min(int(v) for v in exp_cfg["jpeg_quality_levels"])
    min_color = min(int(v) for v in exp_cfg["color_levels"])
    min_short = min(int(v) for v in exp_cfg["short_side_levels"])

    interpolation = str(pipe_cfg["interpolation"])
    color_space = str(pipe_cfg["color_space"])
    align_reference = bool(exp_cfg["reference_alignment"])
    crop_size = int(exp_cfg["artifact_crop_size"])
    dpi = int(config["format_comparison"]["print_dpi"])

    reference = exp_module._load_reference_image(ref_path, color_space=color_space)
    orig_size_kb = ref_path.stat().st_size / 1024.0
    x0, y0, cw, ch, _ = _find_crop_box(reference, crop_size)

    variants_spec = [
        (
            "Blocking",
            base_short,
            base_color,
            min_jpeg,
        ),
        (
            "Color Banding",
            base_short,
            min_color,
            base_jpeg,
        ),
        (
            "Blurring / Aliasing",
            min_short,
            base_color,
            base_jpeg,
        ),
    ]

    panels: list[dict] = [
        {
            "header": "Referensi Asli (EXIF-fixed)",
            "params": f"{reference.shape[1]}x{reference.shape[0]} px | Asli",
            "stats": f"Ukuran: {orig_size_kb:.2f} KB | PSNR: Ref | SSIM: 1.0000",
            "image": reference,
        }
    ]

    for label, short_side, color_levels, jpeg_quality in variants_spec:
        resized = exp_module.apply_resize(reference, short_side, interpolation=interpolation)
        quantized = exp_module.apply_color_quantization(resized, color_levels)
        compressed, size_bytes = exp_module.apply_jpeg_compression(quantized, jpeg_quality)
        aligned = _align_to_reference(reference, compressed, align_reference, interpolation)
        metrics = exp_module.evaluate_metrics(
            reference,
            compressed,
            align_reference=align_reference,
            interpolation=interpolation,
        )
        panels.append(
            {
                "header": label,
                "params": f"s={short_side} px, q={jpeg_quality}, lvl={color_levels}",
                "stats": (
                    f"Ukuran: {size_bytes / 1024.0:.2f} KB | "
                    f"PSNR: {metrics['PSNR']:.2f} dB | SSIM: {metrics['SSIM']:.4f}"
                ),
                "image": aligned,
            }
        )

    fig, axes = plt.subplots(2, len(panels), figsize=(16.0, 7.8), dpi=dpi)

    for col_idx, panel in enumerate(panels):
        full_ax = axes[0, col_idx]
        crop_ax = axes[1, col_idx]
        img = panel["image"]

        full_ax.imshow(img)
        rect = patches.Rectangle(
            (x0, y0),
            cw,
            ch,
            linewidth=2.0,
            edgecolor="#ff1e1e",
            facecolor="none",
        )
        full_ax.add_patch(rect)
        full_ax.set_title(
            f"{panel['header']}\n({panel['params']})",
            fontsize=9.5,
            fontweight="bold",
            pad=6,
        )
        full_ax.set_xticks([])
        full_ax.set_yticks([])

        crop = img[y0 : y0 + ch, x0 : x0 + cw]
        crop_ax.imshow(crop, interpolation="nearest")
        crop_ax.set_title(panel["stats"], fontsize=8.5, pad=6)
        crop_ax.set_xticks([])
        crop_ax.set_yticks([])
        for spine in crop_ax.spines.values():
            spine.set_edgecolor("#ff1e1e")
            spine.set_linewidth(1.4)

    axes[0, 0].set_ylabel("Citra Penuh\n(ROI Merah)", fontsize=10, fontweight="bold")
    axes[1, 0].set_ylabel(f"Zoom Crop\n{cw}x{ch} px", fontsize=10, fontweight="bold")

    fig.suptitle(
        f"Perbandingan Bukti Artefak Visual — Sampel {ref_path.parent.name}/{ref_path.name} "
        f"(Crop {cw}x{ch} px pada x={x0}, y={y0})",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )
    fig.tight_layout(rect=(0.0, 0.0, 1.0, 0.93))

    output_path = output_dir / "artifact_comparison.png"
    fig.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    return output_path


def main() -> None:
    config = load_config()
    tables_dir = Path(config["paths"]["tables_dir"])
    figures_dir = Path(config["paths"]["figures_dir"])
    log_path = Path(config["paths"]["log_file"])

    logger = exp_module.setup_logger(log_path, name="visualize_artifacts")
    exp_module.log_run_metadata(logger, int(config["project"]["seed"]))

    results_csv = tables_dir / "experiment_results.csv"
    if not results_csv.exists():
        raise FileNotFoundError(
            f"Experiment results not found: {results_csv}. Run 'python src/experiments.py' first."
        )

    t0 = time.perf_counter()
    tradeoff_path = plot_tradeoff_curves(results_csv, figures_dir, config=config)
    exp_module.log_stage_metrics(
        logger=logger,
        stage="plot_tradeoff_curves",
        input_count=len(pd.read_csv(results_csv)),
        output_count=1,
        data_size_bytes=tradeoff_path.stat().st_size,
        duration_sec=time.perf_counter() - t0,
    )

    t1 = time.perf_counter()
    sample_path, sample_class = _select_sample_image(config)
    artifact_path = visualize_artifacts(
        {"reference": sample_path},
        figures_dir,
        config=config,
    )
    exp_module.log_stage_metrics(
        logger=logger,
        stage=f"visualize_artifacts_{sample_class}",
        input_count=1,
        output_count=1,
        data_size_bytes=artifact_path.stat().st_size,
        duration_sec=time.perf_counter() - t1,
    )

    logger.info("Saved figures: %s, %s", tradeoff_path, artifact_path)


if __name__ == "__main__":
    main()
