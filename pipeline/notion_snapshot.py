"""Read a complete Notion data-source snapshot before any local reconciliation."""


def load_data_source_pages(notion, database_id):
    database = notion.databases.retrieve(database_id=database_id)
    sources = database["data_sources"]
    if len(sources) != 1:
        raise RuntimeError("Expected exactly one Notion data source; refusing to reconcile")
    data_source_id = sources[0]["id"]
    params = {"data_source_id": data_source_id, "page_size": 100}
    pages = []
    page_ids = set()
    cursors = set()
    while True:
        batch = notion.data_sources.query(**params)
        if (batch.get("request_status") or {}).get("type") == "incomplete":
            raise RuntimeError("Incomplete Notion query; refusing to reconcile")
        if not isinstance(batch.get("results"), list) or not isinstance(
            batch.get("has_more"), bool
        ):
            raise RuntimeError("Invalid Notion query response; refusing to reconcile")
        for page in batch["results"]:
            page_id = page.get("id")
            if not isinstance(page_id, str) or not page_id or page_id in page_ids:
                raise RuntimeError("Missing or duplicate Notion page ID; refusing to reconcile")
            pages.append(page)
            page_ids.add(page_id)
        if not batch["has_more"]:
            return pages, page_ids
        cursor = batch.get("next_cursor")
        if not isinstance(cursor, str) or not cursor or cursor in cursors:
            raise RuntimeError("Invalid Notion pagination cursor; refusing to reconcile")
        cursors.add(cursor)
        params["start_cursor"] = cursor
