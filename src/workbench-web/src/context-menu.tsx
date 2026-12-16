import React,{useEffect,useRef} from 'react';
export function ContextMenu({onClose,children,...props}:React.HTMLAttributes<HTMLDivElement>&{onClose:()=>void}) {
    const ref=useRef<HTMLDivElement>(null);
    useEffect(()=>{
        const menu=ref.current,previous=menu?.ownerDocument.activeElement as HTMLElement|null;
        menu?.querySelector<HTMLButtonElement>('button:not(:disabled)')?.focus({preventScroll:true});
        const owner=menu?.ownerDocument.defaultView;owner?.addEventListener('beforeunload',onClose);
        return()=>{owner?.removeEventListener('beforeunload',onClose);if(previous?.isConnected&&previous.getClientRects().length&&!previous.ownerDocument.querySelector('dialog[open]'))previous.focus({preventScroll:true});};
    },[]);
    return <div role="menu" {...props} ref={ref} onKeyDown={event=>{
        event.stopPropagation();
        if(event.key==='Escape'){event.preventDefault();onClose();return;}
        if(event.key==='Tab'){onClose();return;}
        if(!['ArrowDown','ArrowUp','Home','End'].includes(event.key))return;
        event.preventDefault();
        const buttons=Array.from(ref.current!.querySelectorAll<HTMLButtonElement>('button:not(:disabled)'));
        if(!buttons.length)return;
        const current=buttons.indexOf(event.target as HTMLButtonElement),next=event.key==='Home'?0:event.key==='End'?buttons.length-1:(current+(event.key==='ArrowUp'?-1:1)+buttons.length)%buttons.length;
        buttons[next].focus();
    }}>{children}</div>;
}
