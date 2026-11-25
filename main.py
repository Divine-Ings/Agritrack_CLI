from controllers.app_controller import AgriTrackApp


if __name__ == "__main__":
    app = AgriTrackApp()
    try:
        app.start()
    except KeyboardInterrupt:
        print("")
        print("Closed AgriTrack.")
