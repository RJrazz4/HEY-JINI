package ai.antigem.jini.timeline

import android.content.Context
import org.json.JSONArray
import org.json.JSONObject
import java.io.File

// HEY JINI Timeline Studio MCP (Hero, 19 Dec 2026): native bridge endpoint
// /timeline, tools timeline_create_episode / timeline_render_episode /
// timeline_run_qa / timeline_list_episodes. Episodes phone ke Linux home
// projects/timeline-studio/episodes me rehte hain; wahi folder stdio server
// (timeline-studio/mcp_server.py) bhi use karta hai. Render asal me studio
// pipeline chalata hai — phone par pipeline na ho to jhootha "rendered"
// nahi, saaf queued/setup status milta hai (honest status niyam).
object TimelineMcp {
    private val SLUG = Regex("^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$")

    private fun root(context: Context): File =
        File(context.filesDir, "home/projects/timeline-studio")

    private fun episodesDir(context: Context): File =
        File(root(context), "episodes").apply { mkdirs() }

    private fun audit(context: Context, tool: String, slug: String?, ok: Boolean) {
        runCatching {
            val log = File(root(context), "logs/mcp_audit.jsonl")
            log.parentFile?.mkdirs()
            log.appendText(JSONObject().apply {
                put("ts", System.currentTimeMillis()); put("tool", tool)
                put("slug", slug ?: JSONObject.NULL); put("ok", ok); put("via", "native-bridge")
            }.toString() + "\n")
        }
    }

    private fun tool(name: String, desc: String, props: JSONObject, required: List<String>): JSONObject =
        JSONObject().apply {
            put("name", name); put("description", desc)
            put("inputSchema", JSONObject().apply {
                put("type", "object"); put("properties", props)
                if (required.isNotEmpty()) put("required", JSONArray(required))
            })
        }

    private fun prop(type: String, desc: String): JSONObject =
        JSONObject().apply { put("type", type); put("description", desc) }

    fun tools(): JSONArray = JSONArray().apply {
        put(tool("timeline_create_episode",
            "Create a Timeline Fracture episode (timeline.json) from script beats. Existing episode needs confirm=true.",
            JSONObject().apply {
                put("slug", prop("string", "episode slug, e.g. 1947-radcliffe"))
                put("script_beats", prop("array", "beats: [{text, overlay:[line1,line2]}]"))
                put("config", prop("object", "optional {duration_s}"))
                put("confirm", prop("boolean", "overwrite existing episode"))
            }, listOf("slug", "script_beats")))
        put(tool("timeline_render_episode",
            "Render an episode with the timeline-studio pipeline (Remotion + FFmpeg, -14 LUFS). Needs confirm=true if a final already exists.",
            JSONObject().apply {
                put("slug", prop("string", "episode slug"))
                put("confirm", prop("boolean", "overwrite rendered final"))
            }, listOf("slug")))
        put(tool("timeline_run_qa",
            "Run/read the 6-gate QA scorecard for an episode (qa_report.json + contact sheet path).",
            JSONObject().apply { put("slug", prop("string", "episode slug")) }, listOf("slug")))
        put(tool("timeline_list_episodes",
            "List timeline-studio episodes with duration, beats and final status.",
            JSONObject(), emptyList()))
    }

    private fun result(text: String, isError: Boolean = false): JSONObject =
        JSONObject().apply {
            put("content", JSONArray().put(JSONObject().apply {
                put("type", "text"); put("text", text)
            }))
            if (isError) put("isError", true)
        }

    private fun slugOf(args: JSONObject): String? =
        args.optString("slug").trim().takeIf { SLUG.matches(it) }

    fun call(context: Context, name: String, args: JSONObject): JSONObject {
        val slug = slugOf(args)
        val out = try {
            when (name) {
                "timeline_list_episodes" -> listEpisodes(context)
                "timeline_create_episode" -> createEpisode(context, args, slug)
                "timeline_render_episode" -> renderEpisode(context, args, slug)
                "timeline_run_qa" -> runQa(context, slug)
                else -> result("Unknown timeline tool: $name", true)
            }
        } catch (e: Exception) {
            result("Timeline Studio error: ${e.message ?: e.javaClass.simpleName}", true)
        }
        audit(context, name, slug, !out.optBoolean("isError"))
        return out
    }

    private fun listEpisodes(context: Context): JSONObject {
        val eps = JSONArray()
        episodesDir(context).listFiles()?.filter { it.isDirectory }?.sortedBy { it.name }?.forEach { dir ->
            val tl = File(dir, "timeline.json")
            val j = if (tl.exists()) runCatching { JSONObject(tl.readText()) }.getOrNull() else null
            eps.put(JSONObject().apply {
                put("slug", dir.name)
                put("duration_s", j?.optDouble("duration_s") ?: JSONObject.NULL)
                put("beats", j?.optJSONArray("beats")?.length() ?: 0)
                put("final", if (File(dir, "final.mp4").exists()) "episodes/${dir.name}/final.mp4" else JSONObject.NULL)
            })
        }
        return result(JSONObject().apply {
            put("episodes", eps); put("count", eps.length())
            put("root", "projects/timeline-studio")
        }.toString(2))
    }

    private fun createEpisode(context: Context, args: JSONObject, slug: String?): JSONObject {
        if (slug == null) return result("Invalid slug (chhote akshar, ank, hyphen hi chalenge)", true)
        val beatsIn = args.optJSONArray("script_beats")
            ?: return result("script_beats array chahiye", true)
        if (beatsIn.length() == 0) return result("script_beats khaali hai", true)
        val dir = File(episodesDir(context), slug)
        val tl = File(dir, "timeline.json")
        if (tl.exists() && !args.optBoolean("confirm"))
            return result("Episode '$slug' pehle se hai — overwrite ke liye confirm=true bhejo", true)
        val duration = args.optJSONObject("config")?.optDouble("duration_s", 47.8) ?: 47.8
        val beats = JSONArray()
        for (i in 0 until beatsIn.length()) {
            val b = beatsIn.optJSONObject(i) ?: JSONObject().put("text", beatsIn.optString(i))
            val end = duration * (i + 1) / beatsIn.length()
            beats.put(JSONObject().apply {
                put("start", duration * i / beatsIn.length()); put("end", end)
                put("text", b.optString("text"))
                b.optJSONArray("overlay")?.let { put("overlay", it) }
            })
        }
        dir.mkdirs()
        tl.writeText(JSONObject().apply {
            put("slug", slug); put("duration_s", duration); put("beats", beats)
            put("brand", JSONObject().apply {
                put("gold", "#F5C518"); put("white", "#FFFFFF")
                put("safe_zone", JSONObject().apply { put("x", "10%-90%"); put("y", "16%-26%") })
            })
        }.toString(2))
        return result("Episode '$slug' ban gaya: episodes/$slug/timeline.json (${beats.length()} beats, ${duration}s)")
    }

    private fun renderEpisode(context: Context, args: JSONObject, slug: String?): JSONObject {
        if (slug == null) return result("Invalid slug", true)
        val dir = File(episodesDir(context), slug)
        if (!File(dir, "timeline.json").exists())
            return result("Episode '$slug' nahi mila — pehle timeline_create_episode chalao", true)
        if (File(dir, "final.mp4").exists() && !args.optBoolean("confirm"))
            return result("Final pehle se hai — dobara render ke liye confirm=true bhejo", true)
        val studio = File(root(context), "mcp_server.py")
        File(dir, "render_request.json").writeText(JSONObject().apply {
            put("slug", slug); put("requested_at", System.currentTimeMillis())
            put("status", if (studio.exists()) "queued" else "setup-needed")
        }.toString(2))
        return if (studio.exists()) result(
            "Render queue me gaya: episodes/$slug/render_request.json — studio pipeline (mcp_server.py) use uthayegi. Final banne par timeline_run_qa se 6-gate report milegi.")
        else result(
            "Timeline Studio pipeline phone par abhi installed nahi hai (projects/timeline-studio/mcp_server.py nahi mila). Episode + render_request taiyaar hai; studio install hote hi render chalega. Jhootha rendered daawa nahi kar raha.", true)
    }

    private fun runQa(context: Context, slug: String?): JSONObject {
        if (slug == null) return result("Invalid slug", true)
        val dir = File(episodesDir(context), slug)
        val report = listOf(File(dir, "qa_report.json"), File(root(context), "out/qa_report.json"))
            .firstOrNull { it.exists() }
            ?: return result("QA report nahi mila — pehle render karo, phir QA chalega (6 gates: ffprobe, LUFS, silence drop, safe zone, cut velocity, loop seam)", true)
        val j = runCatching { JSONObject(report.readText()) }.getOrNull()
            ?: return result("qa_report.json padha nahi gaya", true)
        return result(JSONObject().apply {
            put("slug", slug); put("passed", j.optInt("passed", -1)); put("of", 6)
            put("report", j)
            put("contact_sheet", "projects/timeline-studio/out/contact_sheet.png")
        }.toString(2))
    }
}
