PLANS = {
    "FREE": {
        "vip_quota": 10,
        "vip_model": "gpt-4.1-mini",
        "fallback_model": "gpt-3.5-turbo",
        "total_quota": 500,
        "payload_history_messages": 10,
        "file_limit_per_session": 5,
    },
    "PRO": {
        "vip_quota": 100,
        "vip_model": "gpt-4o",
        "fallback_model": "gpt-4o-mini",
        "total_quota": 2000,
        "payload_history_messages": 20,
        "file_limit_per_session": 15,
    }
}