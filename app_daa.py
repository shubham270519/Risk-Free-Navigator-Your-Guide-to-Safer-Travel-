from flask import Flask, render_template, request, redirect, url_for
import backend  # your safe path finder logic here

app = Flask(__name__)

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        source = request.form.get("source")
        destination = request.form.get("destination")

        if not source or not destination:
            return render_template("index.html", error="Please enter both source and destination.")

        # Run your backend code to get path and map filename
        map_file = backend.run_safe_path(source, destination)  # implement this function

        if not map_file:
            return render_template("index.html", error="Could not find safe path. Try different locations.")

        # Redirect to result page with map
        return redirect(url_for("result", mapfile=map_file))

    return render_template("index.html")

@app.route("/result")
def result():
    mapfile = request.args.get("mapfile")
    if not mapfile:
        return redirect(url_for("index"))
    return render_template("result.html", mapfile=mapfile)

if __name__ == "__main__":
    app.run(debug=True)
