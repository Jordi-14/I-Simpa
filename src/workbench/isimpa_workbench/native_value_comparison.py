"""Compare scalar receiver/room values with explicit identity and unit support."""
from .wire_contract import validate


def populate(service,result,left,right,bands,reasons,notices):
    from .native_analysis import _basis,_energies,_levels,quantity_difference
    spec=result['definition'];matched=0
    if spec['referenceReceiverId']:left=[d for d in left if d['receiverId']==spec['referenceReceiverId']]
    for a in left:
        b=next((d for d in right if d['receiverId']==(spec['alternativeReceiverId'] or a['receiverId'])),None)
        if b is None:
            notices.append(a.get('receiverLabel','Value')+': no corresponding captured value.');continue
        basis=_basis(a['quantity'],b['quantity']);same=a['positionM']==b['positionM']
        if not same and spec['pairing']!='explicit':basis.append('Different observation positions need an explicit location pair.')
        if a['receiverId']!=b['receiverId'] and spec['pairing']!='explicit':basis.append('Different receiver identities need an explicit location pair.')
        av=_levels(_energies(service.datasets[a['datasetId']],bands),a['quantity'])[0];bv=_levels(_energies(service.datasets[b['datasetId']],bands),b['quantity'])[0]
        allowed=not reasons and not basis and av is not None and bv is not None
        unit='dB' if a['quantity']['referenceValue'] else a['quantity']['unit']
        result['metrics'].append({'id':a['receiverId'],'label':a.get('receiverLabel','Captured value')+' · '+a.get('quantityLabel',a['quantity']['quantityId']),'unit':unit,'reference':av,'alternative':bv,'difference':quantity_difference(bv,av,a['quantity']) if allowed else None,'status':'available' if allowed else 'unavailable' if av is None or bv is None else 'context','reason':' '.join(reasons+basis)})
        matched+=int(allowed)
    result.update(matchedSamples=matched,excludedSamples=len(left)-matched,differenceAvailable=matched>0,sharedScale=not reasons,windowLabel='Captured scalar band values · no time-series inference')
    result['eligibility']={'status':'compatible' if matched else 'context' if result['metrics'] else 'unavailable','reasons':list(dict.fromkeys(reasons)),'notices':list(dict.fromkeys(notices))}
    validate(result,'ComparisonResult');return result
