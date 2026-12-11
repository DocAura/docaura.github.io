package online.docaura.app;

import android.app.Activity;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Intent;
import android.database.Cursor;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.provider.MediaStore;
import android.provider.OpenableColumns;
import android.util.Base64;
import android.webkit.MimeTypeMap;
import androidx.core.content.FileProvider;
import com.getcapacitor.JSArray;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.util.Arrays;

/** Native helpers: save to Downloads/DocAura, My files, open/share files, and files shared into the app. */
@CapacitorPlugin(name = "DocAuraNative")
public class DocAuraNative extends Plugin {
    static JSObject pending;

    static void capture(Activity a, Intent intent) {
        if (intent == null) return;
        Uri uri = null;
        String action = intent.getAction();
        if (Intent.ACTION_SEND.equals(action)) uri = intent.getParcelableExtra(Intent.EXTRA_STREAM);
        else if (Intent.ACTION_VIEW.equals(action)) uri = intent.getData();
        if (uri == null) return;
        try {
            ContentResolver cr = a.getContentResolver();
            String name = "shared-file";
            try (Cursor c = cr.query(uri, null, null, null, null)) {
                if (c != null && c.moveToFirst()) {
                    int i = c.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                    if (i >= 0) name = c.getString(i);
                }
            } catch (Exception ignored) {}
            String mime = cr.getType(uri);
            if (mime == null) mime = intent.getType();
            InputStream in = cr.openInputStream(uri);
            ByteArrayOutputStream bo = new ByteArrayOutputStream();
            byte[] buf = new byte[65536]; int n;
            while ((n = in.read(buf)) > 0) bo.write(buf, 0, n);
            in.close();
            JSObject o = new JSObject();
            o.put("name", name);
            o.put("mime", mime == null ? "application/octet-stream" : mime);
            o.put("data", Base64.encodeToString(bo.toByteArray(), Base64.NO_WRAP));
            pending = o;
        } catch (Exception e) { pending = null; }
        intent.setAction(null);
    }

    private File myDir() {
        File d = new File(getContext().getFilesDir(), "myfiles");
        if (!d.exists()) d.mkdirs();
        return d;
    }

    private static String mimeOf(String name) {
        String ext = MimeTypeMap.getFileExtensionFromUrl(name.replace(' ', '-'));
        String m = ext == null ? null : MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext.toLowerCase());
        return m == null ? "application/octet-stream" : m;
    }

    @PluginMethod
    public void getShared(PluginCall call) {
        JSObject r = new JSObject();
        if (pending != null) { r.put("file", pending); pending = null; }
        call.resolve(r);
    }

    @PluginMethod
    public void save(PluginCall call) {
        String name = call.getString("name", "docaura-file");
        String data = call.getString("data", "");
        String mime = call.getString("mime", mimeOf(name));
        try {
            byte[] bytes = Base64.decode(data, Base64.DEFAULT);
            // 1. keep a copy in the app for "My files"
            File own = new File(myDir(), name);
            int k = 1;
            String base = name.contains(".") ? name.substring(0, name.lastIndexOf('.')) : name;
            String ext = name.contains(".") ? name.substring(name.lastIndexOf('.')) : "";
            while (own.exists()) { own = new File(myDir(), base + "-" + (k++) + ext); }
            try (FileOutputStream fo = new FileOutputStream(own)) { fo.write(bytes); }
            // 2. save a public copy in Downloads/DocAura
            String where = "Downloads/DocAura";
            if (Build.VERSION.SDK_INT >= 29) {
                ContentValues v = new ContentValues();
                v.put(MediaStore.MediaColumns.DISPLAY_NAME, own.getName());
                v.put(MediaStore.MediaColumns.MIME_TYPE, mime);
                v.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/DocAura");
                Uri u = getContext().getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
                if (u != null) try (OutputStream os = getContext().getContentResolver().openOutputStream(u)) { os.write(bytes); }
            } else {
                File d = new File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS), "DocAura");
                try {
                    d.mkdirs();
                    try (FileOutputStream fo = new FileOutputStream(new File(d, own.getName()))) { fo.write(bytes); }
                } catch (Exception e) { where = "My files"; }
            }
            JSObject r = new JSObject();
            r.put("name", own.getName());
            r.put("where", where);
            call.resolve(r);
        } catch (Exception e) {
            call.reject("Could not save the file: " + e.getMessage());
        }
    }

    @PluginMethod
    public void list(PluginCall call) {
        File[] fs = myDir().listFiles();
        JSArray arr = new JSArray();
        if (fs != null) {
            Arrays.sort(fs, (a, b) -> Long.compare(b.lastModified(), a.lastModified()));
            for (File f : fs) {
                JSObject o = new JSObject();
                o.put("name", f.getName());
                o.put("size", f.length());
                o.put("time", f.lastModified());
                arr.put(o);
            }
        }
        JSObject r = new JSObject();
        r.put("files", arr);
        call.resolve(r);
    }

    private Uri uriFor(String name) {
        File f = new File(myDir(), new File(name).getName());
        if (!f.exists()) return null;
        return FileProvider.getUriForFile(getContext(), getContext().getPackageName() + ".fileprovider", f);
    }

    @PluginMethod
    public void open(PluginCall call) {
        String name = call.getString("name", "");
        Uri u = uriFor(name);
        if (u == null) { call.reject("File not found"); return; }
        Intent i = new Intent(Intent.ACTION_VIEW);
        i.setDataAndType(u, mimeOf(name));
        i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION | Intent.FLAG_ACTIVITY_NEW_TASK);
        try { getContext().startActivity(Intent.createChooser(i, "Open with").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); call.resolve(); }
        catch (Exception e) { call.reject("No app can open this file"); }
    }

    @PluginMethod
    public void share(PluginCall call) {
        String name = call.getString("name", "");
        Uri u = uriFor(name);
        if (u == null) { call.reject("File not found"); return; }
        Intent i = new Intent(Intent.ACTION_SEND);
        i.setType(mimeOf(name));
        i.putExtra(Intent.EXTRA_STREAM, u);
        i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        getContext().startActivity(Intent.createChooser(i, "Share").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        call.resolve();
    }

    @PluginMethod
    public void read(PluginCall call) {
        File f = new File(myDir(), new File(call.getString("name", "")).getName());
        try (FileInputStream in = new FileInputStream(f)) {
            byte[] b = new byte[(int) f.length()];
            int off = 0, n;
            while (off < b.length && (n = in.read(b, off, b.length - off)) > 0) off += n;
            JSObject r = new JSObject();
            r.put("data", Base64.encodeToString(b, Base64.NO_WRAP));
            r.put("mime", mimeOf(f.getName()));
            call.resolve(r);
        } catch (Exception e) { call.reject("File not found"); }
    }

    @PluginMethod
    public void remove(PluginCall call) {
        File f = new File(myDir(), new File(call.getString("name", "")).getName());
        boolean ok = f.delete();
        JSObject r = new JSObject();
        r.put("deleted", ok);
        call.resolve(r);
    }
}
