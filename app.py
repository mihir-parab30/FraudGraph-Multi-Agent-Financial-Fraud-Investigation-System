"""FraudGraph Streamlit entry point. Run from project root: python -m streamlit run app.py."""
from pathlib import Path
import hashlib
import io
import json
import os
import pandas as pd
import plotly.express as px
import streamlit as st
from dotenv import load_dotenv
from src.integration import read_input, investigate_upload, MAX_UPLOAD_ROWS
from src.graph_investigation import build_transaction_graph, network_figure
from src.multi_agent_workflow import ModelRouter, answer_question, flagged, MODELS

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / '.env')
st.set_page_config(page_title='FraudGraph | Investigation Desk', page_icon='🔎', layout='wide')
# Native Streamlit components keep the UI compatible with light and dark themes.
# No external assets or additional dependencies are needed.
st.markdown("""
<style>
.block-container {max-width: 1440px; padding-top: 2.6rem; padding-bottom: 2rem;}
[data-testid="stMetric"] {border-radius: 12px;}
[data-testid="stSidebar"] [data-testid="stRadio"] label {padding: 0.1rem 0;}
</style>
""", unsafe_allow_html=True)
st.caption('FINANCIAL INTELLIGENCE  /  AML INVESTIGATION')
st.title('FraudGraph | Investigation desk')
st.caption('Five coordinated agents · Transaction-level evidence · Human review required')
st.sidebar.title('FraudGraph')
st.sidebar.caption('AML investigation prototype')
st.sidebar.header('Investigation settings')
source = st.sidebar.radio('Transaction source', ['Built-in demo', 'Upload CSV'])
max_cases = st.sidebar.slider('Maximum AI cases', 1, 5, 3)
router = ModelRouter()
with st.sidebar.expander('Model configuration', expanded=False):
    for provider in MODELS:
        st.caption(f'{router.model(provider)}: ' + ('key configured' if router.available(provider) else 'key missing'))
    st.caption('Keys present does not guarantee API access. See Model Performance for actual execution.')
st.sidebar.caption(f'Upload limit: {MAX_UPLOAD_ROWS:,} rows. Amounts remain in native currencies.')
consent = st.sidebar.checkbox('I authorize sending relevant synthetic or de-identified evidence to OpenAI / Google APIs')
if source == 'Built-in demo':
    path = ROOT / 'data/fraudgraph_demo_transactions.csv'
    if not path.is_file():
        st.error('Place fraudgraph_demo_transactions.csv in data/.'); st.stop()
    payload = path.read_bytes()
else:
    uploaded = st.sidebar.file_uploader('Transaction CSV', type=['csv'])
    if uploaded is None:
        st.info('Upload a CSV, or choose the built-in demo.'); st.stop()
    payload = uploaded.getvalue()
    if len(payload) > 75 * 1024**2:
        st.error('File exceeds the 75 MB application limit.'); st.stop()
fingerprint = hashlib.sha256(source.encode() + b'\0' + payload).hexdigest()
if st.session_state.get('data_id') != fingerprint:
    for k in ['result','questions','tx','data_error']:
        st.session_state.pop(k,None)
    st.session_state['data_id'] = fingerprint
    try: st.session_state['tx'] = read_input(io.BytesIO(payload))
    except (ValueError, TypeError, pd.errors.ParserError) as exc: st.session_state['data_error'] = str(exc)
if 'data_error' in st.session_state:
    st.error(st.session_state['data_error']); st.stop()
tx = st.session_state['tx']
st.sidebar.success(f'{len(tx):,} transactions validated')
if st.sidebar.button('Run investigation', type='primary', width="stretch", disabled=not consent or not any(router.available(p) for p in MODELS)):
    st.session_state.pop('result',None); st.session_state['questions'] = []
    stages={'anomaly_detection':(15,'Training/calibrating detector and screening transactions'), 'pattern_analysis':(35,'Pattern findings ready'), 'graph_investigation':(50,'Finding graph cycles and communities'), 'investigation':(65,'Generating evidence-backed reports'), 'adversarial_review':(85,'Reviewing findings independently')}
    progress=st.progress(0,text='Starting investigation')
    def update(stage):
        value, message=stages[stage]; progress.progress(value,text=message)
    try:
        st.session_state['result']=investigate_upload(tx,router,max_cases,update, reference_file=ROOT / 'data/HI-Small_Trans.csv' if source == 'Built-in demo' else None)
        st.session_state['run_case_limit'] = max_cases
        progress.progress(100,text='Investigation complete')
    except (ValueError, RuntimeError) as exc:
        progress.empty(); st.error(str(exc)); st.stop()
    except Exception as exc:
        progress.empty(); st.error(f'Workflow stopped ({type(exc).__name__}). Check your environment and input.'); st.stop()
result=st.session_state.get('result')
if result is None:
    st.info('Review the input below, then authorize API use and select Run investigation. No data is sent before you run it.')
    c=st.columns(3); c[0].metric('Transactions',f'{len(tx):,}',border=True); c[1].metric('Accounts',f'{len(set(tx.sender_account)|set(tx.receiver_account)):,}',border=True); c[2].metric('Currencies',tx.currency.nunique(),border=True)
    st.dataframe(tx.drop(columns=['is_fraud','scenario','injected_scenario','source'],errors='ignore').head(100),width="stretch")
    st.caption('Canonical required fields: transaction_id, timestamp, sender_account, receiver_account, amount. Currency is optional; missing values are not assumed to be USD. Original IBM headers are supported. Detector needs at least five distinct timestamps and sufficient train/calibration rows.')
    st.stop()

clean=result['transactions']; a=result['anomaly_scores']; p=result['pattern_findings']; g=result['graph_findings']; cases=result['cases']; meta=g['metadata']
alerts=a.loc[flagged(a)]
reviewed=sum(c.get('status')=='reviewed' for c in cases)
independent=sum(c.get('status')=='reviewed' and c.get('independent_provider') is True for c in cases)
page=st.sidebar.radio('Explore results',['Overview','Anomaly Detection','Pattern Analysis','Graph Explorer','Investigation Reports','AI Assistant','Model Performance'])
st.sidebar.divider()
st.sidebar.caption('Investigation complete · ' + f"{result['seconds']:.1f} s")
if st.session_state.get('run_case_limit',max_cases)!=max_cases:
    st.sidebar.info('Case limit changed. Run again to apply it.')
cols=st.columns(5)
for col,label,value in zip(cols,['Transactions','Anomaly flags','Pattern events','Cycles','Reviewed cases'],[len(clean),len(alerts),len(p),len(g['cycles']),reviewed]):
    col.metric(label,f'{value:,}',border=True)
st.caption(f"{source} · Last workflow: {result['seconds']:.2f} s · Priority scores are heuristics, not fraud probabilities.")
if reviewed < len(cases): st.warning('Some reports lack completed review. Inspect their status and original evidence.')
elif independent < reviewed: st.warning(f'{reviewed-independent} reviewed case(s) did not receive independent cross-provider review. Inspect the report before relying on it.')


def table(rows):
    st.dataframe(pd.DataFrame(rows),width="stretch",hide_index=True)


def evidence(ids):
    rows=clean[clean.transaction_id.isin(ids)].sort_values('timestamp',kind='stable')
    if rows.empty: st.caption('No transaction IDs cited for this response.')
    else: table(rows)
    return rows


def chart(fig, height=340):
    fig.update_layout(height=height,margin=dict(l=10,r=20,t=15,b=15),font=dict(size=13))
    st.plotly_chart(fig,width="stretch",config={'displaylogo':False})


def horizontal_counts(frame, label, value, axis_title, color='#568DCE'):
    data=frame.sort_values(value,ascending=True)
    fig=px.bar(data,x=value,y=label,orientation='h',text=value,labels={value:axis_title,label:''})
    fig.update_traces(marker_color=color,textposition='auto',texttemplate='%{x:.2f}' if axis_title=='Total seconds' else '%{x:,.0f}')
    fig.update_xaxes(rangemode='tozero')
    chart(fig, max(230, min(510, 26*len(data)+85)))


def show_evidence_facts(rows):
    """Deterministic facts, not LLM-generated. Never add across currencies."""
    if rows.empty: return
    times=rows.groupby('timestamp',dropna=False).size().reset_index(name='transactions')
    totals=rows.groupby('currency',dropna=False).agg(transactions=('transaction_id','size'),gross_transfer_amount=('amount','sum')).reset_index()
    left,right=st.columns(2)
    with left:
        st.markdown('**Transactions by timestamp (UTC)**')
        table(times)
    with right:
        st.markdown('**Gross transfer amounts by currency**')
        table(totals)
        st.caption('Sum of cited transfer legs, not unique funds or losses.')


def show_network(fig):
    # Presentation only: keep graph geometry, edges, IDs and hover evidence intact.
    for trace in fig.data:
        if trace.mode=='markers+text':
            trace.update(marker=dict(size=17,color='#277DA1',line=dict(width=1,color='#9DD6E8')),textfont=dict(size=12))
        elif trace.mode=='lines':
            trace.line.width=max(1.5,float(trace.line.width or 1)*1.4)
    for annotation in fig.layout.annotations:
        if annotation.showarrow:
            annotation.update(arrowsize=1.5,arrowwidth=1.6)
    fig.update_layout(height=500,margin=dict(l=24,r=24,t=60,b=25))
    st.plotly_chart(fig,width="stretch",config={'displaylogo':False})


if page=='Overview':
    st.subheader('Investigation overview')
    st.caption('Review the strongest signals first, then inspect the transaction evidence in the corresponding page.')
    left,right=st.columns([1,1])
    with left:
        with st.container(border=True):
            st.markdown('**Transaction counts by currency**')
            cur=clean.groupby('currency',as_index=False).size().rename(columns={'size':'transactions'})
            horizontal_counts(cur,'currency','transactions','Transactions')
    with right:
        with st.container(border=True):
            st.markdown('**Behavioral pattern events**')
            counts=pd.Series([x['pattern_type'] for x in p],dtype=str).value_counts().rename_axis('pattern').reset_index(name='events')
            counts['pattern']=counts['pattern'].str.replace('_',' ').str.title()
            if len(counts): horizontal_counts(counts,'pattern','events','Events','#CD9661')
            else: st.info('No pattern events detected.')
            st.caption('Events can overlap; they are not confirmed fraud cases.')
        with st.container(border=True):
            st.markdown('**AI review coverage**')
            st.metric('Cross-provider reviews',f'{independent}/{reviewed}')
            st.caption('Independent models assess evidence, not criminal intent.')
    st.subheader('Agent execution')
    names=['Anomaly detection','Pattern analysis','Graph investigation','Investigation','Adversarial review']
    trace=result.get('trace',[])
    for col,name in zip(st.columns(5),names):
        with col:
            with st.container(border=True):
                st.markdown(f'**{name}**')
                token=name.lower().replace(' ','_')
                st.caption('Stage executed' if any(token in str(t) for t in trace) else 'Not recorded')
    with st.expander('Execution trace and input preview'):
        st.write(' → '.join(trace)); table(clean.head(100))
elif page=='Anomaly Detection':
    st.subheader('Transaction anomaly screening')
    st.caption('Isolation Forest scores are empirical anomaly percentiles, not probabilities of fraud. The demo uses a reference-trained detector; custom uploads fit their own detector.')
    x,y=st.columns(2)
    x.metric('Flagged at calibrated threshold',f'{len(alerts):,}',border=True)
    y.metric('Highest anomaly score',f"{a['anomaly_score'].max():.4f}" if len(a) else 'N/A',border=True)
    if alerts.empty: st.info('No transactions met the calibrated flag threshold. Scores are still available. Pattern and graph agents may identify review-worthy activity independently.')
    fig=px.histogram(a,x='anomaly_score',nbins=25,labels={'anomaly_score':'Anomaly percentile'})
    fig.update_traces(marker_color='#568DCE'); chart(fig,310)
    show=st.checkbox('Only flagged transactions',value=not alerts.empty)
    merged=clean.merge(alerts if show else a,on='transaction_id',validate='one_to_one').sort_values('anomaly_score',ascending=False)
    st.markdown('**Transactions ranked by anomaly score**')
    table(merged)
    st.download_button('Download scored transactions',merged.to_csv(index=False),'anomaly_scores.csv','text/csv')
elif page=='Pattern Analysis':
    st.subheader('Behavioral patterns')
    st.caption('Events may share transactions. USD-only amount rules are illustrative, not legal determinations.')
    kinds=sorted({x['pattern_type'] for x in p})
    for col,kind in zip(st.columns(3),['rapid_fire','round_amount','structuring']):
        col.metric(kind.replace('_',' ').title(),sum(x['pattern_type']==kind for x in p),border=True)
    selected=st.selectbox('Pattern type',['All']+kinds,format_func=lambda x:x.replace('_',' ').title())
    chosen=[x for x in p if selected=='All' or x['pattern_type']==selected]
    if not chosen: st.info('No matching pattern events.')
    else:
        table([{'pattern_type':x['pattern_type'],'transactions':len(x['transaction_ids']),'anchor_transaction_id':x['anchor_transaction_id'],'description':x['description']} for x in chosen])
        st.markdown('**Inspect supporting transactions**')
        i=st.selectbox('Select event',range(len(chosen)),format_func=lambda i:f"{chosen[i]['pattern_type']} · {chosen[i]['anchor_transaction_id']}")
        st.write(chosen[i]['description']); evidence(chosen[i]['transaction_ids'])
elif page=='Graph Explorer':
    st.subheader('Directed transaction network')
    st.caption('Red links highlight selected evidence; arrows show direction. Community membership and centrality do not imply fraud.')
    mode=st.radio('Graph view',['Cycles','Communities','Accounts'],horizontal=True)
    network=build_transaction_graph(clean)
    if mode=='Cycles':
        if not g['cycle_evidence']: st.info('No cycles found within configured search limits.')
        else:
            c=st.selectbox('Cycle',g['cycle_evidence'],format_func=lambda x:x['cycle_id'])
            left,right=st.columns(2); left.metric('Accounts in cycle',len(c['accounts']),border=True); right.metric('Evidence transactions',len(c['transaction_ids']),border=True)
            show_network(network_figure(network,c['accounts'],c['transaction_ids']))
            st.markdown('**Cycle evidence**'); evidence(c['transaction_ids'])
    elif mode=='Communities':
        if not g['clusters']: st.info('No eligible communities.')
        else:
            c=st.selectbox('Community',g['clusters'],format_func=lambda x:f"{x['cluster_id']} · {len(x['accounts'])} accounts")
            show_network(network_figure(network,c['accounts'])); evidence(c['transaction_ids'])
    else:
        cent=pd.DataFrame(g['centrality'])
        if not cent.empty:
            with st.expander('Top 100 accounts by centrality'): table(cent.head(100))
            selected=st.selectbox('Account (top 100 by centrality)',cent.account_id.head(100).tolist())
            neighbors=list(dict.fromkeys([selected]+sorted(set(network.predecessors(selected))|set(network.successors(selected)))))
            show_network(network_figure(network,neighbors))
            table(clean[(clean.sender_account==selected)|(clean.receiver_account==selected)])
        else: st.info('No accounts to display.')
    with st.expander('Search limits and graph metadata'): st.json(meta)
elif page=='Investigation Reports':
    st.subheader('Reviewed investigation leads')
    st.caption('Compare AI drafts, reviewer assessments and source evidence. An upheld lead is a recommendation for manual review, not a fraud determination.')
    if not cases: st.info('No investigation candidates under current settings.')
    for case in cases:
        with st.expander(f"{case['case_id']} | {case['priority']} · {case['priority_score']:.1f}/100 | {case.get('reviewer_verdict','unavailable').title()}",expanded=True):
            left,right=st.columns(2)
            left.metric('Priority score',f"{case['priority_score']:.1f}/100",border=True)
            right.metric('Review verdict',str(case.get('reviewer_verdict','unavailable')).title(),border=True)
            if case.get('status')=='reviewed' and case.get('independent_provider') is True: st.success('Independent cross-provider review completed.')
            else: st.warning('Independent cross-provider review not verified. Treat the draft as unconfirmed.')
            st.markdown('**Investigation draft**'); st.caption(f"Model: {case.get('model_used','unavailable')}"); st.write(case['summary'])
            st.markdown('**Adversarial reviewer assessment**'); st.caption(f"Model: {case.get('reviewer_model','none')}"); st.write(case.get('reviewer_notes','Unavailable'))
            st.caption('The reviewer may challenge the draft and may also make mistakes. Use the facts below to resolve discrepancies; the draft is not automatically rewritten.')
            st.markdown('**Source evidence · computed directly from cited transactions**')
            rows=evidence(case['evidence_ids']); show_evidence_facts(rows)
            st.markdown('**Limitations**'); st.write(case.get('limitations','Not provided'))
    st.download_button('Download case reports (JSON)',json.dumps(cases,indent=2,default=str),'case_reports.json','application/json',width="stretch")
elif page=='AI Assistant':
    st.subheader('Ask about the active investigation')
    st.caption('Answers use bounded transaction evidence. They cannot establish criminal intent.')
    accounts=sorted(set(clean.sender_account)|set(clean.receiver_account))
    left,right=st.columns(2)
    account=left.selectbox('Optional account scope',['']+accounts,format_func=lambda x:x or 'Top cases / dataset summary')
    cycle=right.selectbox('Optional cycle scope',['']+[c['cycle_id'] for c in g['cycle_evidence']],format_func=lambda x:x or 'No selected cycle')
    if not st.session_state.get('questions'):
        st.info('Try asking which transactions warrant review, what evidence supports a cycle, or what legitimate explanations could account for a pattern.')
    for q,r in st.session_state.get('questions',[]):
        with st.chat_message('user'): st.write(q)
        with st.chat_message('assistant'):
            st.write(r['answer']); st.caption(f"Model: {r.get('model_used')} | {r.get('limitations','')}")
            if r.get('scope_truncated'): st.caption('The answer uses a limited subset of matching transactions.')
            if r.get('evidence_ids'):
                with st.expander(f"Supporting evidence · {len(r['evidence_ids'])} cited transaction(s)"): evidence(r['evidence_ids'])
    question=st.chat_input('Which transfers warrant review, and why?',disabled=not consent)
    if question:
        with st.spinner('Checking relevant evidence...'):
            try: response=answer_question(question,result,router,account=account or None,cycle_id=cycle or None)
            except (ValueError,RuntimeError): response={'answer':'Question could not be processed. Narrow its scope and retry.','evidence_ids':[],'model_used':'none'}
        st.session_state.setdefault('questions',[]).append((question,response)); st.rerun()
else:
    st.subheader('Performance and reproducibility')
    evaluation=result.get('detection_evaluation',{})
    st.markdown('**Detection evaluation**'); st.write(evaluation.get('evaluation_mode','Current upload: chronological holdout (labels used locally only)'))
    metrics=evaluation.get('metrics',{})
    if metrics: table(pd.DataFrame(metrics).T.reset_index(names='method'))
    else: st.info('Demo overlaps reference training data; independent holdout metrics are not reported.' if 'reference_rows' in evaluation else 'No ground-truth labels supplied; precision, recall and F1 cannot be calculated.')
    with st.expander('Detector configuration and stage timings'): st.json({k:v for k,v in evaluation.items() if k!='metrics'})
    st.markdown('**Current workflow API telemetry**')
    telemetry=pd.DataFrame(result['telemetry'])
    if telemetry.empty: st.info('No API attempts recorded.')
    else:
        ok=telemetry.status.eq('ok').sum()
        left,mid,right=st.columns(3)
        left.metric('Successful API attempts',f'{ok}/{len(telemetry)}',border=True)
        mid.metric('Models with successful responses',telemetry.loc[telemetry.status.eq('ok'),'model'].nunique(),border=True)
        right.metric('Cross-provider reviewed cases',f'{independent}/{reviewed}',border=True)
        table(telemetry)
        st.download_button('Download current API telemetry',telemetry.to_csv(index=False),'current_workflow_telemetry.csv','text/csv')
    st.divider(); st.subheader('Reference model benchmark')
    st.caption('Previously executed Member 3 notebook, not the active upload. One case, three tasks per model.')
    path=ROOT/'outputs/model_comparison.csv'
    if path.exists():
        data=pd.read_csv(path); successful=data[data['status'].eq('ok')]
        if not successful.empty:
            fig=px.bar(successful,x='task',y='seconds',color='model',barmode='group',labels={'seconds':'Response time (s)','task':'Task','model':'Model'})
            fig.update_layout(legend=dict(orientation='h',y=-0.24,x=0)); chart(fig,390)
        with st.expander('Model benchmark data'): table(data.drop(columns=['output'],errors='ignore'))
    else: st.info('Reference file model_comparison.csv not found.')
    path=ROOT/'outputs/routing_comparison.csv'
    if path.exists():
        data=pd.read_csv(path)
        if {'strategy','total_seconds'}<=set(data.columns):
            st.markdown('**Routing vs. single-model latency**'); horizontal_counts(data,'strategy','total_seconds','Total seconds')
        with st.expander('Routing benchmark data'): table(data)
    else: st.info('Reference file routing_comparison.csv not found.')
    st.caption('Quality and costs are unmeasured unless populated in the original benchmark. A small benchmark does not prove general model superiority.')
