// The canvas uses COCO image pixels internally and scales with its column.
export default function ({parentElement, data, setTriggerValue}) {
    const canvas = parentElement.querySelector("canvas");
    const ctx = canvas.getContext("2d");
    canvas.width = data.width;
    canvas.height = data.height;
    const photo = new Image();
    let start = null;
    function draw(region) {
        if (!photo.complete || !photo.naturalWidth) return;
        ctx.drawImage(photo, 0, 0, canvas.width, canvas.height);
        ctx.lineWidth = 2;
        for (const {id, box} of data.boxes) {
            ctx.strokeStyle = "#ffb627";
            ctx.strokeRect(...box);
            ctx.font = "bold 13px sans-serif";
            const y = Math.min(canvas.height - 16, box[1]);
            const x = Math.min(canvas.width - ctx.measureText(id).width - 8, box[0]);
            ctx.fillStyle = "#241a04";
            ctx.fillRect(x, y, ctx.measureText(id).width + 8, 16);
            ctx.fillStyle = "#fff";
            ctx.fillText(id, x + 4, y + 13);
        }
        if (region) {
            ctx.fillStyle = "rgba(0, 135, 255, .15)";
            ctx.fillRect(...region);
            ctx.strokeStyle = "#39bfff";
            ctx.setLineDash([6, 3]);
            ctx.strokeRect(...region);
            ctx.setLineDash([]);
        }
    }
    function point(event) {
        const bounds = canvas.getBoundingClientRect();
        return [
            Math.round(Math.max(0, Math.min(1, (event.clientX - bounds.left) / bounds.width)) * canvas.width),
            Math.round(Math.max(0, Math.min(1, (event.clientY - bounds.top) / bounds.height)) * canvas.height),
        ];
    }
    function rectangle(event) {
        const [x, y] = point(event);
        return [Math.min(start[0], x), Math.min(start[1], y),
                Math.abs(x - start[0]), Math.abs(y - start[1])];
    }
    photo.onload = () => draw(data.region);
    photo.src = data.source;
    canvas.onpointerdown = event => {
        if (!event.isPrimary || event.button !== 0) return;
        start = point(event);
        canvas.setPointerCapture(event.pointerId);
    };
    canvas.onpointermove = event => { if (start && event.isPrimary) draw(rectangle(event)); };
    canvas.onpointerup = event => {
        if (!start || !event.isPrimary) return;
        const region = rectangle(event);
        start = null;
        if (region[2] && region[3]) {
            draw(region);
            setTriggerValue("selection", region);
        } else draw(data.region);
    };
    canvas.onpointercancel = () => { start = null; draw(data.region); };
    return () => { photo.onload = null; };
}
