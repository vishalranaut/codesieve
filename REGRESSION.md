# codesieve regression checks

See [README.md](./README.md) for project context. Use a local test environment and disposable data. These manual scenarios describe expected behavior. Record any mismatch with the revision and the smallest input that reproduces it.

## Symbol kinds

Index a module containing a top-level save function and a class with a save method. Query kind:method and check that only the method survives.

## Call extraction

Put validate() in one function and the same text in a comment in another. Query calls:validate and expect just the caller.

## Identifier boundaries

Index loadUser and load_user in separate modules. Search for user and check that both enter the candidate set.

## Incremental replacement

Rename a function in place and reindex. Check that the old name disappears and the new symbol appears once.

## File removal

Delete one of two indexed files in a temporary fixture. Reindex twice and confirm that only the surviving file contributes hits.
