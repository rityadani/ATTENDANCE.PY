def compute_reward(
    latency_ms,
    recovered_ratio,
    action,
    prev_actions,
    max_latency=500
):
    """
    latency_ms      : current latency
    recovered_ratio : 0.0 → 1.0 (partial → full recovery)
    action          : current action taken
    prev_actions    : list of recent actions
    """

    # 1. Base reward
    reward = 0.0

    # 2. Latency bands
    if latency_ms < 100:
        reward += 1.0          # fast
    elif latency_ms < 300:
        reward += 0.2          # degraded
    else:
        reward -= 1.0          # critical

    # 3. Partial recovery penalty
    # full recovery = no penalty, partial = negative
    reward -= (1.0 - recovered_ratio)

    # 4. Repeated-action decay
    repeat_count = prev_actions.count(action)
    decay = 0.1 * repeat_count
    reward -= decay

    # 5. Normalize reward to [-1, +1]
    reward = max(-1.0, min(1.0, reward))

    return reward
