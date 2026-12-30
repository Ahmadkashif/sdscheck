# sdscheck: spec

**User.** Someone at a chemical distributor who receives suppliers' safety data sheets, ships the products and has to pass new versions on to customers.

**Core idea.** Read a few fields, then compare statements that have to agree. Every finding rests on one section of the federal rules.

## Acceptance criteria

1. The reader gets the date, hazard classes, transport entry and flash point from several makers' layouts, and its score on unseen sheets is reported next to a simple reader's where there are enough of them.
2. A UN number, name, class or packing group that the federal table does not allow is a `conflict`.
3. A hazard in section 2 that section 14 leaves out, or the reverse, is flagged, and clean sheets are not.
4. What cannot be read is `unread`, never clear.
5. Every finding carries its section, a link and a quote that is found word for word in the regulation.
6. Comparing two versions shows changed hazards and transport entries but ignores layout, and lists the customers who are owed the new sheet.
7. Bad input gives a clear error, and the demo runs offline.

## Out of scope

- Deciding a product's hazards from its ingredients or tests.
- Air, sea and non-US rules, and working out exceptions.
- Scans.
- Keeping or republishing anyone's sheets.
