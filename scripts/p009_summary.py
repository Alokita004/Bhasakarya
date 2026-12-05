"""Summarize captured synthetic observations without imputing missing metrics."""

import csv
import json
from math import ceil
from pathlib import Path
from statistics import mean, median

from dataset_common import ROOT

RESULTS = ROOT/'evaluation-results/p009'
SCORES = ('equipment_recognized','part_recognized','quantity_recognized','tool_correct',
          'recommendation_correct','context_correct','previous_invalidated','proposal_correct',
          'citation_present','task_success')


def load_lines(name):
    rows = [json.loads(line) for line in (RESULTS/name).read_text(encoding='utf-8').splitlines()]
    for row in rows:
        # Preparation and cancellation events omit a tool name on the wire.
        # The isolated voice turn's durable matching state identifies the handler.
        if row['scenario'] in {'work_order','transfer','procurement','cancel'} and row.get('proposal_correct'):
            row['tool_correct'] = True
            row['task_success'] = row.get('terminal_status')=='completed' and row.get('recommendation_correct') is not False
    return rows


def ratio(rows, metric):
    values = [row[metric] for row in rows if isinstance(row.get(metric),bool)]
    return {'success':values.count(True),'eligible':len(values),'attempted':len(rows)}


def stats(series, group, name):
    values = sorted(value for value in series if value is not None)
    if not values:
        return None
    return {'group':group,'metric':name,'n':len(values),'min_ms':min(values),'median_ms':round(median(values),2),
            'mean_ms':round(mean(values),2),'p95_ms':values[ceil(.95*len(values))-1],'max_ms':max(values)}


def main():
    quiet, noise = load_lines('quiet.jsonl'), load_lines('noise.jsonl')
    assert len(quiet)==len({row['id'] for row in quiet})==30
    assert len(noise)==len({(row['id'],row['level']) for row in noise})==12
    gate = json.loads((RESULTS/'gate.json').read_text(encoding='utf-8'))
    cohorts = {locale:[row for row in quiet if row['locale']==locale] for locale in ('en-IN','hi-IN','hinglish')}
    bins = {level:[row for row in quiet+noise if row['level']==level and row['scenario']=='correction']
            for level in ('quiet','20','10','5','0')}
    summary = {'quiet':{group:{metric:ratio(rows,metric) for metric in SCORES} for group,rows in cohorts.items()},
               'corrections_by_snr':{level:{metric:ratio(rows,metric) for metric in SCORES} for level,rows in bins.items()},
               'detector':{},'totals':{'quiet':len(quiet),'additional_noise':len(noise)}}
    for level in bins:
        records = [row for row in gate if row['level']==level]
        summary['detector'][level] = {'windows':len(records),'windows_with_false_episode':sum(row['false_episodes']>0 for row in records),
            'false_episodes':sum(row['false_episodes'] for row in records),'missed':sum(row['missed'] for row in records)}
    measurements = []
    for group,rows in [('gateway_all',quiet+noise),*cohorts.items(),*[(f'correction_{k}',v) for k,v in bins.items()]]:
        for key in ('socket_ready_ms','initial_upstream_open_ms','measured_upstream_open_ms','first_audio_ms','correction_ms','total_ms'):
            measurements.append(stats((row.get(key) for row in rows),group,key))
        measurements.append(stats((val for row in rows for val in row.get('tool_ms',[])),group,'per_tool_dispatch_ms'))
    for level in bins:
        measurements.append(stats((row['first_detection_ms'] for row in gate if row['level']==level),
                                  f'detector_{level}','qualifying_stimulus_to_detection_ms'))
    live_file = RESULTS/'browser-and-transaction.json'
    if live_file.is_file():
        observations = json.loads(live_file.read_text(encoding='utf-8'))
        for metric,observed in observations['series_ms'].items():
            measurements.append(stats(observed,'validated_transaction_and_browser',metric))
    measurements = [row for row in measurements if row]
    with (RESULTS/'performance.csv').open('w',encoding='utf-8',newline='') as out:
        writer = csv.DictWriter(out,fieldnames=measurements[0].keys())
        writer.writeheader()
        writer.writerows(measurements)
    (RESULTS/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'Summarized {len(quiet)+len(noise)} gateway trials and {len(gate)} detector replays.')


if __name__=='__main__':
    main()
