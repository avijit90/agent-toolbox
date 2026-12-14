exports.up = (pgm) => pgm.createTable("quotes", { id: "id" });
exports.down = (pgm) => pgm.dropTable("quotes");
