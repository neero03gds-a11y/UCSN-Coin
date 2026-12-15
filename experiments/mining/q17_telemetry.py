"""Q17: receiver-side work samples and block-only adaptation, in target intervals T."""
import json
import platform

import numpy as np


SEEDS = (402, 403, 404)
TRIALS = 20_000
WINDOW = 0.5
WINDOWS = 5
LIMIT = 5
DIRECT, EXTERNAL = 4, 36  # equal-weight work samples per T, separate from full blocks
DIRECT_BYTES, AUX_BYTES = 115, 583  # S04 block JSON size increments; traffic proxies


def rounded(value):
    return round(float(value), 6)


def probability(mask):
    return rounded(mask.mean())


def detection(counts, ends, first_block):
    flags = counts <= LIMIT
    detected = flags.any(axis=1)
    first = np.where(detected, ends[np.arange(len(ends)), flags.argmax(axis=1)], np.inf)
    return {
        "flagged_bins_fraction": probability(flags),
        "first_window_probability": probability(flags[:, 0]),
        "by_half_T": probability(first <= WINDOW),
        "by_one_T": probability(first <= 1),
        "any_in_observation": probability(detected),
        "p50_T_among_detected": rounded(np.median(first[detected])) if detected.any() else None,
        "before_next_block_in_observation": probability(first < first_block),
    }


def samples(rng, phase, next_block_draw):
    # At t=0 change begins. First bin straddles it unless phase is zero.
    ends = (WINDOW - phase[:, None]) + WINDOW * np.arange(WINDOWS)
    starts = ends - WINDOW
    before = np.maximum(0, -starts)
    during = np.maximum(0, np.minimum(ends, 1) - np.maximum(starts, 0))
    after = np.maximum(0, ends - np.maximum(starts, 1))
    direct = rng.poisson(DIRECT * WINDOW, ends.shape)
    ext_before = rng.poisson(EXTERNAL * before)
    ext_during = rng.poisson(EXTERNAL * during)
    ext_after = rng.poisson(EXTERNAL * after)
    healthy = direct + ext_before + ext_during + ext_after
    exit_counts = direct + ext_before
    # Node A buffers external samples from [0,1) and receives the backlog at 1.
    # B remains on time. Windows are [start,end), including for t=1.
    release = (starts <= 1) & (ends > 1)
    delayed = healthy - ext_during + release * ext_during.sum(axis=1)[:, None]
    assert np.allclose(before + during + after, WINDOW)
    assert np.array_equal(delayed.sum(axis=1), healthy.sum(axis=1))
    assert np.array_equal(delayed[ends <= 1], exit_counts[ends <= 1])
    exit_result = detection(exit_counts, ends, 10 * next_block_draw)
    # Scheduled notice assumed delivered through an ideal, zero-latency channel.
    # Notice is forecasting only. A single blocked route still produces a local alert.
    return {
        "planned_notice_received_T": -0.5,
        "unannounced_or_delay_notice_received_T": None,
        "both_nodes_flag_same_bin_by_one_T_exit": exit_result["by_one_T"],
        "both_nodes_flag_same_bin_by_one_T_delay": probability(
            ((delayed <= LIMIT) & (healthy <= LIMIT) & (ends <= 1)).any(axis=1)
        ),
        "planned_exit_work_signal": exit_result,
        "sudden_exit_work_signal": exit_result.copy(),
        "healthy": detection(healthy, ends, next_block_draw),
        "delivery_delay_A": detection(delayed, ends, next_block_draw),
        "delivery_delay_B": detection(healthy, ends, next_block_draw),
        "both_nodes_flag_same_bin_delay": probability(((delayed <= LIMIT) & (healthy <= LIMIT)).any(axis=1)),
        "wire_proxy": {
            "healthy_bytes_per_link_per_T": rounded((direct * DIRECT_BYTES + (healthy - direct) * AUX_BYTES).mean() / WINDOW),
            "exit_bytes_per_link_first_full_post_event_bin_per_T": rounded(direct[:, 1].mean() * DIRECT_BYTES / WINDOW),
            "delay_peak_bytes_per_link_in_release_bin_mean": rounded((direct * DIRECT_BYTES + (delayed - direct) * AUX_BYTES)[release].mean()),
        },
    }


def blocks(draws, capacity, halflife):
    # Idealized real-valued ASERT schedule. The last accepted block sets the
    # next target. An observation or missing sample cannot change the target.
    elapsed = np.zeros(len(draws))
    gaps = np.empty_like(draws)
    for height in range(draws.shape[1]):
        relative_target = 1 if halflife is None else np.exp2((elapsed - height) / halflife)
        gaps[:, height] = draws[:, height] / (capacity * relative_target)
        elapsed += gaps[:, height]
    assert np.allclose(gaps[:, 0], draws[:, 0] / capacity)
    return {
        "first_mean_T": rounded(gaps[:, 0].mean()),
        "first_p95_T": rounded(np.quantile(gaps[:, 0], 0.95)),
        "blocks_2_to_8_mean_T": rounded(gaps[:, 1:8].mean()),
        "blocks_33_to_64_mean_T": rounded(gaps[:, 32:64].mean()),
    }


def simulate():
    streams = []
    for seed in SEEDS:
        phase_seed, block_seed, aligned_seed, random_seed = np.random.SeedSequence(seed).spawn(4)
        phase = np.random.default_rng(phase_seed).uniform(0, WINDOW, TRIALS)
        draws = np.random.default_rng(block_seed).exponential(size=(TRIALS, 64))
        streams.append((phase, draws, aligned_seed, random_seed))
    draws = np.concatenate([stream[1] for stream in streams])
    # Aggregate statistics across trials, preserving each independent seed.
    observations = {}
    for layout in ("aligned", "random_phase"):
        pieces = []
        for phase, unit_draws, aligned_seed, random_seed in streams:
            rng = np.random.default_rng(aligned_seed if layout == "aligned" else random_seed)
            pieces.append(samples(rng, np.zeros_like(phase) if layout == "aligned" else phase, unit_draws[:, 0]))
        observations[layout] = dict(zip(map(str, SEEDS), pieces))
    return {
        "model": "q17-telemetry-v1", "numpy_version": np.__version__, "python_version": platform.python_version(),
        "seeds": SEEDS, "trials_per_seed": TRIALS, "window_T": WINDOW, "windows": WINDOWS, "threshold": LIMIT,
        "planned_notice_T": -0.5, "delay_release_T": 1, "direct_rate": DIRECT, "external_rate": EXTERNAL,
        "observations_by_seed": observations,
        "block_only": {
            name: {rule: blocks(draws, capacity, halflife) for rule, halflife in
                   (("fixed", None), ("asert_like_8T", 8), ("asert_like_32T", 32))}
            for name, capacity in (("normal_or_telemetry_delay", 1), ("planned_or_sudden_exit", 0.1))
        },
    }


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2, allow_nan=False))
