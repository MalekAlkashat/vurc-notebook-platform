// Immutable source objects are staged before board.json selects a commit by ETag.
const notebookRoot = 'notebook/v1/';
const notebookKinds = ['tasks', 'logs', 'files', 'runs', 'steps', 'people'];
const notebookKey = value => typeof value === 'string' && /^[a-zA-Z0-9_-]{1,70}$/.test(value);
const notebookBytes = value => new TextEncoder().encode(JSON.stringify(value));
const notebookHash = async bytes => [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))].map(n => n.toString(16).padStart(2, '0')).join('');
async function objectBytes(object) {
 if (!object) throw Error('A notebook source object is missing.');
 return new Uint8Array(await new Response(object.body).arrayBuffer());
}
const notebookPath = path => typeof path === 'string' && (
 /^notebook\/v1\/(commits|requests|exports)\/[a-f0-9-]{36}\.json$/.test(path) ||
 /^notebook\/v1\/records\/(tasks|logs|files|runs|steps|people)\/[a-zA-Z0-9_-]{1,70}\/[a-f0-9]{64}\.json$/.test(path) ||
 /^notebook\/v1\/assets\/[a-f0-9]{24}\/original$/.test(path)
);
