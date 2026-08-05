# NWDAF origin/cell schema note

The NWDAF persistence schema now carries real attribution metadata for each data point:

- Added `origin` and `cell_id` columns to `nwdaf_data_points`.
- The Go NWDAF collector writes one abnormal-behaviour data point per SUPI in the attribution snapshot, with the row-level IMSI/origin/cell_id fields populated from the live attribution record.
- Existing SQLite databases are upgraded safely at startup through the existing idempotent `ALTER TABLE ... ADD COLUMN` path in the DB engine, so old `sacore.db` files continue to work without data loss.
- Older rows created before this change will have `NULL` values for `origin`/`cell_id` until new data is collected; the export API returns those as `null` for backward compatibility.
