import assert from "node:assert/strict";
import {BoardHistory, scaleStrokes, boardLayout} from "../static/drawing-data.js";

const portrait=boardLayout(376,724);
assert.ok(portrait.height>723 && portrait.width>375,"new phone boards fill the available portrait space");
const rotated=boardLayout(724,250,portrait.exportHeight);
assert.equal(rotated.exportHeight,portrait.exportHeight,"rotation retains the saved board dimensions");
assert.ok(rotated.width<=724 && rotated.height<=250,"the complete drawing fits after rotation");
assert.equal(rotated.height/rotated.width,portrait.exportHeight/1600,"rotation cannot stretch the strokes");
const legacy=boardLayout(376,724,1000);
assert.equal(legacy.exportHeight,1000,"old device drafts retain their original landscape dimensions");
assert.equal(legacy.height,235);

const stroke={penColor:"#fff19a",compositeOperation:"multiply",minWidth:10,maxWidth:10,dotSize:10,
  points:[{x:13,y:27,pressure:.5,time:123},{x:310,y:99,pressure:.8,time:135}]};
const saved=structuredClone(stroke);
const phone=scaleStrokes([stroke],.25);
assert.deepEqual(scaleStrokes(phone,4),[stroke],"phone/desktop resize preserves exact world coordinates and widths");
assert.deepEqual(stroke,saved,"resizing must not mutate the cached source");
assert.equal(phone[0].compositeOperation,"multiply","highlight composition survives recovery");
assert.equal(phone[0].points[1].pressure,.8);
const next={...structuredClone(stroke),penColor:"#245bc4"};
const board=new BoardHistory([stroke]);board.stroke(next);board.clear();
assert.equal(board.strokes.length,0);board.undo();assert.deepEqual(board.strokes,[stroke,next]);
board.undo();assert.deepEqual(board.strokes,[stroke]);board.redo();assert.deepEqual(board.strokes,[stroke,next]);
board.redo();assert.equal(board.strokes.length,0,"redo of Clear clears the entire board");
board.undo();board.undo();board.stroke({...next,penColor:"#bb3030"});
assert.equal(board.redoStack.length,0,"a new stroke branches history instead of restoring discarded strokes");
assert.equal(board.strokes.length,2);
console.log("Drawing resize/recovery and undo/redo/clear history passed.");
