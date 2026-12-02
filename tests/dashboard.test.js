const fs = require("fs");
const assert = require("assert");
const html = fs.readFileSync("services/web/index.html", "utf8");
assert(html.includes("Create Attendance Event"));
assert(html.includes("Student Check-In"));
assert(html.includes("Export CSV"));
console.log("Dashboard UI checks passed.");
