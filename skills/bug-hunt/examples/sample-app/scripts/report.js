// Build-time helper: groups note counts for the admin report. Runs on the developer's machine only.
const _ = require("lodash");
module.exports = (rows) => _.groupBy(rows, "owner_id");
