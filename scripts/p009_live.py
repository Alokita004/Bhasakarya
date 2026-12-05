"""Measure synthetic utterances through the authenticated loopback Live gateway."""

import argparse
import asyncio
from base64 import b64encode
import json
import os
import re
from time import monotonic
from uuid import uuid4
import wave

import httpx
from websockets.asyncio.client import connect
from websockets.exceptions import WebSocketException

from p009_audio import OUT, ROOT

API = 'http://127.0.0.1:8011/api/v1'
ORIGIN = 'http://127.0.0.1:5184'
RESULTS = ROOT/'evaluation-results/p009'
EXPECTED = {
    'equipment':('C07',None,None,'get_equipment_details',None,None),
    'part':('C07','SP001',None,'check_inventory',None,None),
    'quantity':('C07','SP002',2,'evaluate_stock_options','stock_reservation',None),
    'knowledge':('C07',None,None,'search_knowledge',None,None),
    'inventory':('C07','SP001',1,'evaluate_stock_options','stock_transfer',None),
    'work_order':('C07',None,None,'prepare_work_order',None,'work_order'),
    'transfer':('C07','SP001',1,'prepare_stock_transfer','stock_transfer','stock_transfer'),
    'procurement':('P02','SP004',2,'prepare_procurement_request','procurement','procurement'),
    'cancel':(None,None,None,'correct_voice_context',None,'cancelled'),
    'correction':('C08','SP006',2,'correct_voice_context','stock_reservation','stock_reservation'),
}


def elapsed(at):
    return round((monotonic()-at)*1000,2)


def compact(text):
    text = text.upper().translate(str.maketrans('०१२३४५६७८९','0123456789'))
    for spoken, value in (('डब्ल्यू','W'),('एच','H'),('एस','S'),('सी','C'),('पी','P'),
                          ('ए','A'),('शून्य','0'),('सात','7'),('आठ','8'),('छह','6'),('चार','4')):
        text = text.replace(spoken,value)
    words = 'ZERO ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE'.split()
    text = re.sub(r'\b(?:'+'|'.join(words)+r')\b',lambda m:str(words.index(m[0])),text)
    return re.sub(r'[^A-Z0-9]','',text)


def quantity_found(text, quantity):
    if quantity is None:
        return None
    words = {1:'one|एक|ek|१',2:'two|दो|do|२'}
    return bool(re.search(rf'(?<![\w-])(?:{quantity}(?=$|[^\w]|sp\d|एस)|{words[quantity]}(?!\w))',
                          text.casefold()))


def checked(response):
    if response.is_error:
        error = response.json().get('error',{})
        raise ValueError(error.get('code') or f'HTTP_{response.status_code}')
    return response.json()


async def frame(socket, kind, payload=None):
    await socket.send(json.dumps({'v':1,'type':kind,'id':str(uuid4()),'payload':payload or {}}))


async def next_frame(socket):
    data = json.loads(await socket.recv())
    if data['type']=='error':
        raise ValueError(data['payload'].get('code','VOICE_ERROR'))
    return data['type'],data['payload']


async def wait_for(socket, event):
    while True:
        name, body = await next_frame(socket)
        if name==event:
            return body
        if name=='turn.completed':
            raise ValueError(f'MISSING_{event.upper().replace(".","_")}')


async def speak(socket, path, skip_frames=0):
    with wave.open(str(path),'rb') as signal:
        signal.setpos(skip_frames)
        samples = signal.readframes(signal.getnframes()-skip_frames)
    started = monotonic()
    for index, start in enumerate(range(0,len(samples),640)):
        await frame(socket,'audio.in',{'chunk_seq':index,'pcm_b64':b64encode(samples[start:start+640].ljust(640,b'\0')).decode()})
        await asyncio.sleep(max(0,started+(index+1)*.02-monotonic()))
    await frame(socket,'input.end')
    return monotonic()


async def collect(socket, ended):
    observations = {'text':[],'tools':set(),'errors':set(),'tool_ms':[]}
    while True:
        event, data = await next_frame(socket)
        if event.startswith('transcript') and data['speaker']=='user':
            observations['text'].append(data['text'])
        elif event=='audio.out':
            observations.setdefault('first_audio_ms',elapsed(ended))
        elif event=='agent.activity':
            observations['tools'].update(row['tool'] for row in data['events'] if row.get('tool'))
            observations['errors'].update(row['code'] for row in data['events'] if row.get('code'))
            observations['tool_ms'].extend(data.get('tool_ms',[]))
        elif event=='inventory.snapshot':
            observations['decision'] = data.get('decision')
        elif event=='action.updated':
            observations['action'] = data['action']
        elif event=='context.updated':
            observations['correction'] = data['context']
            observations['correction_ms'] = elapsed(ended)
        elif event=='knowledge.citations':
            observations['citations'] = data['citations']
        elif event=='turn.completed':
            observations['turn_status'] = data['status']
            return observations


async def measure(client, sample):
    scenario = sample['scenario']
    supplement = scenario in {'cancel','correction'}
    equipment_id = 'a-p-02' if scenario=='procurement' else 'a-c-07'
    started = monotonic()
    context = checked(await client.post('/contexts',json={'equipment_id':equipment_id,'plant_id':'plant-a'}))
    old = None
    if supplement:
        old = checked(await client.post('/actions',headers={'Idempotency-Key':str(uuid4())},json={
            'kind':'work_order','plant_id':'plant-a','session_id':context['session_id'],'context_version':0,
            'payload':{'equipment_id':equipment_id,'issue':'Synthetic benchmark precondition','priority':'routine'}}))
    before = monotonic()
    ticket = checked(await client.post('/voice/tickets',headers={'Origin':ORIGIN},json={
        'plant_id':'plant-a','session_id':context['session_id'],'context_version':0}))
    clip = OUT/f"{sample['id']}-{sample['level']}.wav"
    async with connect(API.replace('http','ws',1)+'/ws/voice',origin=ORIGIN,proxy=None,open_timeout=12) as socket:
        await frame(socket,'session.start',{'ticket':ticket['ticket'],'locale':sample['locale'],
                    'mode':'barge_in' if supplement else 'push_to_talk'})
        await wait_for(socket,'session.ready')
        socket_ms = elapsed(before)
        await frame(socket,'input.start',{'allow_proposal':scenario in {'work_order','transfer','procurement','correction'}})
        accepted = await wait_for(socket,'input.ready')
        initial_open = accepted.get('upstream_open_ms')
        if supplement:
            await speak(socket,OUT/'en01-quiet.wav')
            await wait_for(socket,'audio.out')
            await frame(socket,'input.barge',{'generation':1,'playback_stop_ms':0})
            accepted = await wait_for(socket,'input.ready')
        # For correction, the first second of noise warms the offline gate. The
        # following second is included in the real gateway input before speech.
        ended = await speak(socket,clip,16000 if scenario=='correction' else 0)
        result = await collect(socket,ended)
    observed = ''.join(result['text'])
    equipment, part, qty, tool, route, kind = EXPECTED[scenario]
    action = result.get('action') or {}
    decision = result.get('decision') or {}
    details = action.get('payload',{})
    context_ok = result.get('correction',{}).get('equipment_id')=='a-c-08' if scenario=='correction' else None
    previous = checked(await client.get('/actions/'+old['id'])) if old else {}
    invalidated = previous.get('status')=='invalidated' if scenario=='correction' else None
    cancelled = previous.get('status')=='cancelled' if scenario=='cancel' else None
    cited = result.get('citations',[])
    citation_ok = None
    if scenario=='knowledge':
        citation_ok = bool(cited)
        for item in cited:
            path = item.get('url','')
            if not (item.get('document_id') and item.get('revision') and item.get('locator') and path.startswith('/api/v1/')):
                citation_ok = False
                break
            if (await client.get(path.removeprefix('/api/v1'))).status_code!=200:
                citation_ok = False
                break
    assignment_ok = (not part or details.get('part_id')==part.lower().replace('sp','sp-')) and (
        qty is None or details.get('demand_quantity',details.get('quantity'))==qty)
    proposal_ok = (action.get('kind')==kind and action.get('status')=='proposed' and assignment_ok
                   if kind and kind!='cancelled' else cancelled)
    entry = {key:sample[key] for key in ('id','locale','scenario','level','snr_db','wav_sha256')}
    matching_preparation = bool(proposal_ok) and scenario in {'work_order','transfer','procurement','cancel'}
    entry.update(equipment_recognized=equipment in compact(observed) if equipment else None,
                 part_recognized=part in compact(observed) if part else None, quantity_recognized=quantity_found(observed,qty),
                 tool_correct=tool in result['tools'] or matching_preparation,
                 tools=sorted(result['tools']), tool_errors=sorted(result['errors']),
                 proposal_correct=proposal_ok, context_correct=context_ok, previous_invalidated=invalidated,
                 recommendation_correct=decision.get('recommendation')==route if route else None, citation_present=citation_ok,
                 socket_ready_ms=socket_ms, initial_upstream_open_ms=initial_open,
                 measured_upstream_open_ms=accepted.get('upstream_open_ms'), first_audio_ms=result.get('first_audio_ms'),
                 tool_ms=result['tool_ms'], correction_ms=result.get('correction_ms'), total_ms=elapsed(started),
                 terminal_status=result['turn_status'])
    checks = [entry[key] for key in ('tool_correct','proposal_correct','context_correct','previous_invalidated',
                                    'recommendation_correct','citation_present') if entry[key] is not None]
    entry['task_success'] = bool(checks) and all(checks) and result['turn_status']=='completed'
    return entry


async def run(samples, name, jobs):
    password = os.environ.get('BHASHA_DEMO_PASSWORD') or (ROOT/'.tools/demo-password.txt').read_text().strip()
    log = RESULTS/f'{name}.jsonl'
    semaphore = asyncio.Semaphore(jobs)
    async with httpx.AsyncClient(base_url='http://127.0.0.1:9099',trust_env=False,timeout=10) as auth:
        async def cohort(index, locale):
            identity = checked(await auth.post('/identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=demo-emulator-key',
                json={'email':f'emp-{index:03}@bhashakarya.example','password':password,'returnSecureToken':True}))
            async with httpx.AsyncClient(base_url=API,trust_env=False,timeout=12,
                    headers={'Authorization':f"Bearer {identity['idToken']}"}) as client:
                config = checked(await client.get('/agent/config'))
                if config['provider']!='gemini_live':
                    raise RuntimeError('The dedicated test API must use the configured live provider')
                for sample in [item for item in samples if item['locale']==locale]:
                    async with semaphore:
                        try:
                            async with asyncio.timeout(110):
                                result = await measure(client,sample)
                        except (TimeoutError,WebSocketException,httpx.HTTPError,ValueError) as error:
                            result = {key:sample[key] for key in ('id','locale','scenario','level','snr_db','wav_sha256')}
                            result.update(task_success=False,error=str(error) if type(error) is ValueError else type(error).__name__)
                        with log.open('a',encoding='utf-8') as stream:
                            stream.write(json.dumps(result,ensure_ascii=False)+'\n')
                        print(f"{sample['id']} {sample['level']} success={result['task_success']}",flush=True)
        await asyncio.gather(*(cohort(index,locale) for index,locale in enumerate(('en-IN','hi-IN','hinglish'),1)))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',choices=('quiet','noise','correction-recheck'))
    parser.add_argument('--jobs',type=int,choices=(1,2,3),default=3)
    args = parser.parse_args()
    RESULTS.mkdir(parents=True,exist_ok=True)
    (RESULTS/f'{args.run}.jsonl').write_text('',encoding='utf-8')
    manifest = json.loads((OUT/'manifest.json').read_text(encoding='utf-8'))
    if args.run=='correction-recheck':
        selected = [row for row in manifest if row['scenario']=='correction' and row['level'] in {'quiet','20'}]
    else:
        selected = [row for row in manifest if (row['level']=='quiet') == (args.run=='quiet')]
    asyncio.run(run(selected,args.run,args.jobs))
