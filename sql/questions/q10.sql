select (select count(*) from std) - (select count(*) from dedup) as duplicate_rows_removed;
