import SignaturePad from "./vendor/signature-pad.js";
import {BOARD_WIDTH, BOARD_HEIGHT, BoardHistory, scaleStrokes, boardLayout} from "./drawing-data.js";

export function drawingBoard(api) {
  const $=id=>document.getElementById(id), dialog=$("drawing-dialog"), canvas=$("drawing-canvas");
  const pens=[["Black","#202b32"],["Blue","#245bc4"],["Red","#bb3030"],["Green","#237745"],["Purple","#8148ac"],["Orange","#ce6716"]];
  const markers=[["Yellow","#fff19a"],["Pink","#ffc5dc"],["Mint","#b7efce"]];
  const history=new BoardHistory();
  let pad, strokeRenderer, cssWidth=0, boardHeight=null, modified=false, drawing=false, exporting=false, pendingResize=false, highlightFrame;
  const layer=document.createElement("canvas"), baseline=document.createElement("canvas");
  layer.width=baseline.width=BOARD_WIDTH;layer.height=baseline.height=BOARD_HEIGHT;
  let tool="pen", ink=pens[0][1], marker=markers[0][1];
  const feedback=(text,error=false)=>{ $("drawing-feedback").textContent=text; $("drawing-feedback").classList.toggle("error",error); };
  const changed=()=>{ modified=true; canvas.dispatchEvent(new Event("change",{bubbles:true})); };
  function closePalette() {$("drawing-palette-menu").open=false;$("drawing-palette-menu").querySelector("summary").focus();}
  function configure() {
    const size=Number($("drawing-thickness").value);
    if (pad && cssWidth) {
      const diameter=(tool==="highlight" ? [20,40,70] : [4,9,18])[size];
      pad.minWidth=pad.maxWidth=pad.dotSize=diameter/2 * cssWidth/BOARD_WIDTH;
      pad.penColor=tool==="eraser" ? "#ffffff" : tool==="highlight" ? marker : ink;
      pad.compositeOperation=tool==="highlight" ? "multiply" : "source-over";
    }
    for (const button of $("drawing-pens").querySelectorAll("button")) button.setAttribute("aria-pressed",String(tool==="pen" && button.dataset.color===ink));
    for (const button of $("drawing-markers").querySelectorAll("button")) button.setAttribute("aria-pressed",String(tool==="highlight" && button.dataset.color===marker));
    $("drawing-eraser").setAttribute("aria-pressed",String(tool==="eraser"));
    $("drawing-current-color").style.background=tool==="eraser" ? "#ffffff" : tool==="highlight" ? marker : ink;
    $("drawing-palette-menu").querySelector("summary").title=`${tool==="eraser" ? "Eraser" : tool==="highlight" ? "Highlighter" : "Ink"} · ${$("drawing-thickness").selectedOptions[0].text}`;
    $("drawing-undo").disabled=exporting || !history.undoStack.length;
    $("drawing-redo").disabled=exporting || !history.redoStack.length;
    $("drawing-clear").disabled=exporting || !history.strokes.length;
    $("drawing-attach").disabled=exporting || !history.strokes.length;
    $("drawing-stroke-count").textContent=`${history.strokes.length} ${history.strokes.length===1 ? "stroke" : "strokes"}`;
  }
  function read() { return pad && cssWidth ? scaleStrokes(pad.toData(),BOARD_WIDTH/cssWidth) : history.strokes; }
  function composite(groups, base) {
    const context=canvas.getContext("2d");context.save();context.setTransform(1,0,0,1,0,0);
    context.globalCompositeOperation="source-over";
    if(base)context.drawImage(base,0,0);else{context.fillStyle="#ffffff";context.fillRect(0,0,BOARD_WIDTH,canvas.height);}
    for(const group of groups) {
      // Flatten each stroke once: multiplying individual curve dots creates dark seams.
      strokeRenderer.fromData([{...group,compositeOperation:"source-over"}]);
      context.globalCompositeOperation=group.compositeOperation;context.drawImage(layer,0,0);
    }
    context.restore();
  }
  function paint() {
    if (pad && cssWidth) {pad.fromData(scaleStrokes(history.strokes,cssWidth/BOARD_WIDTH));composite(history.strokes);}
    configure();
  }
  function fit() {
    if (!dialog.open) return;
    if (drawing) { pendingResize=true; return; }
    const bounds=$("drawing-surface").getBoundingClientRect();
    if (!bounds.width || !bounds.height) return;
    const layout=boardLayout(bounds.width-2,bounds.height-2,modified || history.strokes.length ? boardHeight : null);
    boardHeight=layout.exportHeight;
    if (Math.abs(layout.width-cssWidth)<.1 && canvas.height===boardHeight) return;
    cssWidth=layout.width; canvas.width=BOARD_WIDTH; canvas.height=boardHeight;
    layer.height=baseline.height=boardHeight;
    canvas.style.width=`${layout.width}px`;canvas.style.height=`${layout.height}px`;
    canvas.getContext("2d").setTransform(BOARD_WIDTH/cssWidth,0,0,BOARD_WIDTH/cssWidth,0,0);
    paint();
  }
  function open() {
    if (exporting) return;
    if (!dialog.open) dialog.showModal();
    document.documentElement.classList.add("drawing-active");
    $("drawing-palette-menu").open=false;
    if (!pad) {
      strokeRenderer=new SignaturePad(layer,{backgroundColor:"rgba(0,0,0,0)"});strokeRenderer.off();
      pad=new SignaturePad(canvas,{backgroundColor:"#ffffff",minDistance:1,throttle:8});
      pad.addEventListener("beginStroke",()=>{drawing=true;modified=true;baseline.getContext("2d").drawImage(canvas,0,0);});
      pad.addEventListener("afterUpdateStroke",()=>{
        if(tool!=="highlight")return;
        cancelAnimationFrame(highlightFrame);
        highlightFrame=requestAnimationFrame(()=>{if(drawing)composite(read().slice(-1),baseline);});
      });
      pad.addEventListener("endStroke",()=>{
        cancelAnimationFrame(highlightFrame);
        drawing=false;
        const groups=read();
        if (groups.length>history.strokes.length) history.stroke(groups.at(-1));
        paint(); changed();
        if (pendingResize) {pendingResize=false;fit();}
      });
    }
    fit(); paint();
    feedback("Draw with a finger, stylus or mouse. Attach PNG adds it to this entry; Save entry submits it.");
  }
  for (const [target,colors,mode] of [["drawing-pens",pens,"pen"],["drawing-markers",markers,"highlight"]]) {
    for (const [name,color] of colors) {
      const button=document.createElement("button");button.type="button";button.dataset.color=color;
      button.className="drawing-swatch";button.style.setProperty("--swatch",color);
      button.title=button.ariaLabel=`${name} ${mode==="pen" ? "ink" : "highlighter"}`;
      button.onclick=()=>{tool=mode;if(mode==="pen")ink=color;else marker=color;configure();closePalette();};
      $(target).append(button);
    }
  }
  $("drawing-open").onclick=open;
  $("drawing-close").onclick=()=>{if(!exporting)dialog.close();};
  dialog.addEventListener("cancel",event=>{if(exporting)event.preventDefault();else if($("drawing-palette-menu").open){event.preventDefault();closePalette();}});
  dialog.addEventListener("close",()=>{
    document.documentElement.classList.remove("drawing-active");
    if(drawing) {
      const groups=read();if(groups.length>history.strokes.length)history.stroke(groups.at(-1));
      cancelAnimationFrame(highlightFrame);drawing=false;pad.off();pad.on();paint();
    }
    if(modified)changed();
  });
  $("drawing-thickness").onchange=configure;
  $("drawing-eraser").onclick=()=>{tool="eraser";configure();closePalette();};
  for (const [id,action] of [["drawing-undo","undo"],["drawing-redo","redo"],["drawing-clear","clear"]]) {
    $(id).onclick=()=>{history[action]();paint();changed();feedback(action==="clear" ? "Board cleared. Undo restores it." : "");};
  }
  new ResizeObserver(fit).observe($("drawing-surface"));
  $("drawing-attach").onclick=async()=>{
    if(exporting || drawing || !history.strokes.length)return;
    exporting=true;configure();pad.off();$("drawing-controls").disabled=true;$("drawing-close").disabled=true;
    try {
      const blob=await new Promise((resolve,reject)=>canvas.toBlob(value=>value ? resolve(value) : reject(new Error("PNG export failed. Your drawing is still open.")),"image/png"));
      const file=new File([blob],`drawing-${new Date().toISOString().replace(/[:.]/g,"-")}-${crypto.randomUUID().slice(0,6)}.png`,{type:"image/png"});
      const result=await api.attach(file);
      if (!result) return;
      if (result.cached) {
        modified=false;
        await api.clearDraft().catch(()=>api.status("Drawing attached. A device recovery copy could not be cleared.",true));
        history.replace([]);paint();boardHeight=null;
      }
      dialog.close();
    } catch(error){feedback(error.message || "Could not attach the PNG. Your drawing is retained.",true);}
    finally{exporting=false;pad.on();$("drawing-controls").disabled=false;$("drawing-close").disabled=false;configure();}
  };
  configure();
  return {dirty:()=>modified,
    draft:()=>modified ? {value:{issueId:api.issue(),height:boardHeight || BOARD_HEIGHT,strokes:read(),tool,ink,marker,thickness:$("drawing-thickness").value}} : null,
    restore(value){history.replace(value.strokes);boardHeight=value.height || BOARD_HEIGHT;tool=value.tool;ink=value.ink;marker=value.marker;$("drawing-thickness").value=value.thickness;modified=true;open();},
    discard(){modified=false;history.replace([]);paint();boardHeight=null;dialog.close();}};
}
