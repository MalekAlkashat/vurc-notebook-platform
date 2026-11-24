// Coordinates are stored in export pixels, so resize/orientation changes preserve the board.
export const BOARD_WIDTH = 1600, BOARD_HEIGHT = 1000;
export function boardLayout(width, height, savedHeight) {
  const exportHeight=savedHeight || Math.round(BOARD_WIDTH * Math.min(4,Math.max(.25,height/width)));
  const displayWidth=Math.min(width,height * BOARD_WIDTH/exportHeight);
  return {exportHeight,width:displayWidth,height:displayWidth * exportHeight/BOARD_WIDTH};
}
export function scaleStrokes(groups, factor) {
  return groups.map(group => ({...group,
    minWidth:group.minWidth * factor, maxWidth:group.maxWidth * factor, dotSize:group.dotSize * factor,
    points:group.points.map(point => ({...point, x:point.x * factor, y:point.y * factor}))}));
}

export class BoardHistory {
  constructor(strokes = []) { this.replace(strokes); }
  replace(strokes) { this.strokes = strokes; this.undoStack = strokes.map(group=>({type:"stroke",group})); this.redoStack = []; }
  stroke(group) { this.strokes = [...this.strokes, group]; this.undoStack.push({type:"stroke",group}); this.redoStack = []; }
  clear() { if (!this.strokes.length) return; this.undoStack.push({type:"clear",previous:this.strokes}); this.strokes = []; this.redoStack = []; }
  undo() { const item=this.undoStack.pop(); if (!item) return; this.strokes=item.type==="clear" ? item.previous : this.strokes.slice(0,-1); this.redoStack.push(item); }
  redo() { const item=this.redoStack.pop(); if (!item) return; this.strokes=item.type==="clear" ? [] : [...this.strokes,item.group]; this.undoStack.push(item); }
}
