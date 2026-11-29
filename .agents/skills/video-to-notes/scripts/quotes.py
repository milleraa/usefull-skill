def quote_errors(plan, segments):
    for item in plan:
        nearby = ' '.join(s['text'] for s in segments if s['end'] >= item['start'] - 3
                          and s['start'] <= item['end'] + 3)
        if not item['quote'].strip() or item['quote'] not in nearby:
            yield f"quote not found around {item['start']} s: {item['quote']!r}\nTranscript: {nearby}"
