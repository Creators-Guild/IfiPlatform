"""One file per page type. Imports nothing, so importing one page file
doesn't drag in the others and their imports; models/__init__.py imports
them all so Django registers the models."""
