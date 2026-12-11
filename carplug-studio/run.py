"""Starter for CarPlug Studio."""
if __name__ == "__main__":
    from studio import setup
    setup.voices_from_folder()   # a video/audio dropped into "stimmen" becomes a voice automatically
    import app
    app.main()
