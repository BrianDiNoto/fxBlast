"""Thin launcher for fxBlast, called by its shelf button.

Does what R3.7 allows: import from fx_blast, call it, show UI. No business
logic lives here -- that's all in fx_blast.main_window.

PlayblastTool.launch() brings a live window forward, or opens a new one
(and removes a workspace control left by older dockable versions).
Repeated clicks while it is opening are ignored.
"""


def launch():
    from fx_blast.main_window import PlayblastTool
    PlayblastTool.launch()
