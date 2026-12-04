package org.mediaforge.app;
import android.app.Activity;
import android.os.Bundle;
import android.os.Environment;
import android.content.*;
import android.provider.MediaStore;
import android.system.Os;
import android.net.Uri;
import android.view.*;
import android.widget.*;
import android.graphics.Color;
import com.chaquo.python.*;
import com.chaquo.python.android.AndroidPlatform;
import java.io.*;
import java.util.*;

public class MainActivity extends Activity {
    EditText input; TextView list, status, logs; Spinner format, quality; CheckBox consent; Button start;
    volatile boolean stop=false; PyObject engine;
    String[] formats={"mp4","mkv","webm","mov","mp3","ogg","opus","wav","flac","m4a","aac"};
    String[] resolutions={"360","480","720","1080","1440","2160"};
    public class Logger { public void log(String s){runOnUiThread(()->status.setText(s));} }
    int dp(int n){return (int)(n*getResources().getDisplayMetrics().density);}
    TextView label(String t,int size){TextView v=new TextView(this);v.setText(t);v.setTextSize(size);v.setPadding(0,dp(6),0,dp(6));return v;}
    Button button(String t,LinearLayout l){Button b=new Button(this);b.setText(t);l.addView(b);return b;}
    Spinner spinner(String[] a,LinearLayout l){Spinner s=new Spinner(this);ArrayAdapter<String> ad=new ArrayAdapter<>(this,android.R.layout.simple_spinner_dropdown_item,a);s.setAdapter(ad);l.addView(s,new LinearLayout.LayoutParams(-1,dp(48)));return s;}
    @Override public void onCreate(Bundle b){super.onCreate(b);
        if(!Python.isStarted())Python.start(new AndroidPlatform(this));
        engine=Python.getInstance().getModule("engine");
        ScrollView scroll=new ScrollView(this);LinearLayout l=new LinearLayout(this);l.setOrientation(1);l.setPadding(dp(18),dp(18),dp(18),dp(18));scroll.addView(l);setContentView(scroll);
        l.addView(label("MediaForge",30));l.addView(label("Paste mixed text or HTTPS links",16));
        input=new EditText(this);input.setHint("https://…");input.setMinLines(4);input.setGravity(Gravity.TOP);l.addView(input,new LinearLayout.LayoutParams(-1,-2));
        button("Extract / deduplicate",l).setOnClickListener(v->parse());
        list=label("No links",14);list.setTextIsSelectable(true);l.addView(list);
        l.addView(label("Output format",16));format=spinner(formats,l);format.setSelection(4);
        l.addView(label("Maximum resolution",16));quality=spinner(resolutions,l);quality.setSelection(3);
        consent=new CheckBox(this);consent.setText("I have permission to download these files.");l.addView(consent);
        start=button("Download all",l);start.setOnClickListener(v->begin());
        button("Stop after current",l).setOnClickListener(v->stop=true);
        status=label("Ready · Saves to Downloads/MediaForge",14);l.addView(status);
        logs=label("",13);logs.setTextIsSelectable(true);l.addView(logs);
    }
    List<String> parse(){List<String> out=new ArrayList<>();for(PyObject p:engine.callAttr("parse_links",input.getText().toString()).asList())out.add(p.toString());
        list.setText(out.size()+" unique links\n"+String.join("\n",out));return out;}
    void append(String s){runOnUiThread(()->logs.append(s+"\n"));}
    File binaries() throws Exception {
        File d=new File(getFilesDir(),"tools");d.mkdirs();
        for(String n:new String[]{"ffmpeg","ffprobe"}) {
            File link=new File(d,n);if(!link.exists()){try{java.nio.file.Files.deleteIfExists(link.toPath());}catch(Exception ignored){}
            Os.symlink(new File(getApplicationInfo().nativeLibraryDir,"lib"+n+".so").getPath(),link.getPath());}
        }return d;
    }
    void begin(){
        if(!consent.isChecked()){status.setText("Confirm permission first.");return;}
        List<String> urls=parse();if(urls.isEmpty())return;
        String f=format.getSelectedItem().toString(), q=quality.getSelectedItem().toString();
        start.setEnabled(false);stop=false;
        new Thread(()->{
            int ok=0;
            try{
                File tools=binaries();File cache=new File(getCacheDir(),"downloads");cache.mkdirs();
                for(String url:urls){if(stop)break;append(url);
                    try{
                        String path=engine.callAttr("android_download",url,f,q,cache.getPath(),tools.getPath(),new Logger()).toString();
                        File file=new File(path);save(file,f);file.delete();ok++;append("Saved: "+file.getName());
                    }catch(Exception e){append("Failed: "+e.getMessage());}
                }
            }catch(Exception e){append("Setup failed: "+e.getMessage());}
            final int count=ok;runOnUiThread(()->{status.setText(count+"/"+urls.size()+" saved");start.setEnabled(true);});
        }).start();
    }
    void save(File file,String fmt)throws IOException{
        ContentValues cv=new ContentValues();cv.put(MediaStore.Downloads.DISPLAY_NAME,file.getName());
        String mime;
        switch(fmt){case "mp3":mime="audio/mpeg";break;case "ogg":case "opus":mime="audio/ogg";break;case "wav":mime="audio/wav";break;case "flac":mime="audio/flac";break;case "m4a":mime="audio/mp4";break;case "aac":mime="audio/aac";break;case "webm":mime="video/webm";break;case "mkv":mime="video/x-matroska";break;case "mov":mime="video/quicktime";break;default:mime="video/mp4";}
        cv.put(MediaStore.Downloads.MIME_TYPE,mime);cv.put(MediaStore.Downloads.RELATIVE_PATH,Environment.DIRECTORY_DOWNLOADS+"/MediaForge");cv.put(MediaStore.Downloads.IS_PENDING,1);
        ContentResolver cr=getContentResolver();Uri uri=cr.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI,cv);
        if(uri==null)throw new IOException("Cannot create download");
        try(InputStream in=new FileInputStream(file);OutputStream out=cr.openOutputStream(uri)){if(out==null)throw new IOException("Cannot open download");byte[] b=new byte[65536];int n;while((n=in.read(b))!=-1)out.write(b,0,n);}
        catch(IOException e){cr.delete(uri,null,null);throw e;}
        cv.clear();cv.put(MediaStore.Downloads.IS_PENDING,0);cr.update(uri,cv,null,null);
    }
}
