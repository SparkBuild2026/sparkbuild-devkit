# print

- await Pocket.print() opens the system print sheet for the visible page; resolves { printed } (false if the user cancels). No permission is needed. Check (await Pocket.capabilities()).print first and hide the button when false.
- await Pocket.files.exportPDF({ name: "Invoice 2024-05" }) renders the page as A4 pages and lets the user choose where to save it (needs files). Resolves { saved }; cancelling rejects with cancelled.
- Both capture the page as it is rendered now. Before calling, switch to a print-friendly view (hide toolbars and buttons, expand collapsed sections), then restore after the promise settles.
- Add @media print CSS: white background, dark text, no fixed/sticky elements, break-inside: avoid on cards and table rows, and page-break-before for new sections.
