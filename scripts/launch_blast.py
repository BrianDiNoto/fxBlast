"""Thin launcher for fxBlast, called by its shelf button.

Does what R3.7 allows: import from fx_blast, call it, show UI. No business
logic lives here -- that's all in fx_blast.main_window.

PlayblastTool.launch() also handles the control Maya may have restored from
a saved layout (fxBlastWorkspaceControl keeps its name across versions): it
reuses a live window, and replaces a stale control only after Maya has
really removed it. Repeated clicks while it is opening are ignored.
"""


def launch():
    from fx_blast.main_window import PlayblastTool
    PlayblastTool.launch()
