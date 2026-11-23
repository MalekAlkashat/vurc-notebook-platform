import assert from "node:assert/strict";
import { issueGroups } from "../static/issue-picker.js";

const issues = Array.from({length: 7}, (_, i) => ({
  issue_id: "issue-" + i, title: "Issue " + i, purpose: "Shared test",
  submitted_at: "2026-01-01T00:00:00Z"
}));
const entries = issues.slice(0, 6).map((issue, i) => ({
  primary_issue: issue.issue_id, authors: ["student-a"],
  submitted_at: "2026-01-0" + (i + 1) + "T12:00:00Z"
}));
entries.push({primary_issue:"issue-0", authors:["student-b"], submitted_at:"2026-01-09T12:00:00Z"});
entries.push({primary_issue:"issue-1", authors:["student-b"], contributors:["student-a"], submitted_at:"2026-01-08T12:00:00Z"});
const ids = rows => rows.map(row => row.issue_id);
const groups = issueGroups(issues, entries, "student-a", "");
assert.deepEqual(ids(groups.recent), ["issue-1", "issue-5", "issue-4", "issue-3"]);
assert.deepEqual(ids(groups.all), ["issue-0", "issue-1", "issue-5", "issue-4", "issue-3", "issue-2", "issue-6"]);
assert.deepEqual(ids(issueGroups(issues, entries, "student-b", "").recent), ["issue-0", "issue-1"]);
assert.equal(issueGroups(issues, entries, null, "").recent.length, 0);
assert.deepEqual(ids(issueGroups(issues, entries, "student-a", "Issue 2").recent), ["issue-2"]);
assert.equal(issueGroups(issues, entries, "student-a", "missing").all.length, 0);
assert.equal(entries.length, 8);
console.log("Issue suggestions passed for personal recency, all-issue activity, contributors, filtering and new students.");
