package jp.donix.studio;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Bundle;
import android.util.Base64;
import android.webkit.*;
import android.graphics.Color;
import android.view.View;
import android.view.WindowInsets;
import java.io.*;
import org.json.JSONObject;

public class MainActivity extends Activity {
    private static final boolean WORLD_AVAILABLE;
    static {
        boolean ok=false;
        try { System.loadLibrary("donix_world"); ok=true; } catch (UnsatisfiedLinkError | SecurityException ignored) {}
        WORLD_AVAILABLE=ok;
    }
    private static native float[] nativeWorld(float[] pcm,int length,double pitch,double vib,double clarity,double attackMs);
    private WebView web;
    private ValueCallback<Uri[]> picker;
    private PermissionRequest mic;
    private static final int PICK=10, SAVE=11, MIC=12;
    private static final String HOME="https://studio.donix.invalid/index.html";
    private final ExportBridge bridge=new ExportBridge();
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        getWindow().setStatusBarColor(Color.rgb(16,19,25)); getWindow().setNavigationBarColor(Color.rgb(16,19,25));
        web=new WebView(this);web.setBackgroundColor(Color.rgb(16,19,25));
        // Keep the entire WebView viewport (including CSS fixed overlays) inside the system bars.
        android.widget.FrameLayout root=new android.widget.FrameLayout(this);
        root.setBackgroundColor(Color.rgb(16,19,25));
        root.addView(web,new android.widget.FrameLayout.LayoutParams(-1,-1));
        if(android.os.Build.VERSION.SDK_INT>=30){
            getWindow().setDecorFitsSystemWindows(false);
            root.setOnApplyWindowInsetsListener((v,insets)->{
                android.graphics.Insets i=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
                android.graphics.Insets ime=insets.getInsets(WindowInsets.Type.ime());
                v.setPadding(i.left,i.top,i.right,Math.max(i.bottom,ime.bottom));
                return WindowInsets.CONSUMED;
            });
        }
        setContentView(root);
        root.requestApplyInsets();
        WebSettings s=web.getSettings();s.setJavaScriptEnabled(true);s.setDomStorageEnabled(true);s.setAllowFileAccess(false);s.setAllowContentAccess(true);s.setAllowFileAccessFromFileURLs(false);s.setAllowUniversalAccessFromFileURLs(false);s.setMediaPlaybackRequiresUserGesture(false);s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        web.addJavascriptInterface(bridge,"DonixNative");
        web.setWebViewClient(new WebViewClient(){
            @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){return !r.getUrl().toString().equals(HOME);}
            @Override public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest r){
                if(HOME.equals(r.getUrl().toString())){try{return new WebResourceResponse("text/html","UTF-8",getAssets().open("index.html"));}catch(IOException ignored){}}
                if("https://studio.donix.invalid/GeneralUser-GS.sf2".equals(r.getUrl().toString())){
                    try{return new WebResourceResponse("application/octet-stream",null,getAssets().open("GeneralUser-GS.sf2"));}
                    catch(IOException e){return new WebResourceResponse("text/plain","UTF-8",404,"Not Found",java.util.Collections.emptyMap(),new ByteArrayInputStream(new byte[0]));}
                }
                if("https://studio.donix.invalid/GeneralUser-GS-LICENSE.txt".equals(r.getUrl().toString())){
                    try{return new WebResourceResponse("text/plain","UTF-8",getAssets().open("GeneralUser-GS-LICENSE.txt"));}
                    catch(IOException e){return new WebResourceResponse("text/plain","UTF-8",404,"Not Found",java.util.Collections.emptyMap(),new ByteArrayInputStream(new byte[0]));}
                }
                String assetPath=r.getUrl().toString();
                if(assetPath.equals("https://studio.donix.invalid/Fender-Clean.sf2")||assetPath.equals("https://studio.donix.invalid/Fender-Jazz.sf2")){
                    String asset=assetPath.endsWith("Fender-Clean.sf2")?"Fender-Clean.sf2":"Fender-Jazz.sf2";
                    try{return new WebResourceResponse("application/octet-stream",null,getAssets().open(asset));}
                    catch(IOException e){return new WebResourceResponse("text/plain","UTF-8",404,"Not Found",java.util.Collections.emptyMap(),new ByteArrayInputStream(new byte[0]));}
                }
                String realAsset=r.getUrl().getLastPathSegment();
                if("https".equals(r.getUrl().getScheme())&&"studio.donix.invalid".equals(r.getUrl().getHost())&&("Japanese-Voice.json".equals(realAsset)||"Japanese-Voice-LICENSE.txt".equals(realAsset))){
                    try{return new WebResourceResponse(realAsset.endsWith(".json")?"application/json":"text/plain","UTF-8",getAssets().open(realAsset));}
                    catch(IOException e){return new WebResourceResponse("text/plain","UTF-8",404,"Not Found",java.util.Collections.emptyMap(),new ByteArrayInputStream(new byte[0]));}
                }
                if("https".equals(r.getUrl().getScheme())&&"studio.donix.invalid".equals(r.getUrl().getHost())&&realAsset!=null&&java.util.Arrays.asList("Guitar-Nylon.sf2","Real-Kawai.sf2","Real-YamahaGrand.sf2","Real-BassFinger.sf2","Real-BassPick.sf2","Real-Violin.sf2","Real-Strings.sf2","Real-Viola.sf2","Real-Cello.sf2","Real-BlackPearl.sf2","Real-RedZeppelin.sf2","Real-Sample-LICENSE.txt","FreePats-LICENSE.txt","THIRD_PARTY_LICENSES.txt","DONIX-USAGE.txt","WORLD-LICENSE.txt").contains(realAsset)){
                    boolean license=realAsset.endsWith(".txt");
                    try{return new WebResourceResponse(license?"text/plain":"application/octet-stream",license?"UTF-8":null,getAssets().open(realAsset));}
                    catch(IOException e){return new WebResourceResponse("text/plain","UTF-8",404,"Not Found",java.util.Collections.emptyMap(),new ByteArrayInputStream(new byte[0]));}
                }
                if("https".equals(r.getUrl().getScheme())||"http".equals(r.getUrl().getScheme()))return new WebResourceResponse("text/plain","UTF-8",new ByteArrayInputStream(new byte[0]));
                return null;
            }
        });
        web.setWebChromeClient(new WebChromeClient(){
            @Override public boolean onShowFileChooser(WebView w,ValueCallback<Uri[]> callback,FileChooserParams params){if(picker!=null)picker.onReceiveValue(null);picker=callback;try{Intent intent=params.createIntent();if(params.getMode()==FileChooserParams.MODE_OPEN_MULTIPLE)intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE,true);startActivityForResult(intent,PICK);return true;}catch(Exception e){picker=null;callback.onReceiveValue(null);return true;}}
            @Override public void onPermissionRequest(PermissionRequest request){runOnUiThread(()->{String origin=request.getOrigin().toString();if(!origin.equals("https://studio.donix.invalid/")&&!origin.equals("https://studio.donix.invalid")){request.deny();return;} boolean audio=false;for(String r:request.getResources())if(PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(r))audio=true;if(!audio){request.deny();return;}if(checkSelfPermission(Manifest.permission.RECORD_AUDIO)==PackageManager.PERMISSION_GRANTED)request.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});else{if(mic!=null)mic.deny();mic=request;requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO},MIC);}});}
            @Override public void onPermissionRequestCanceled(PermissionRequest r){if(mic==r)mic=null;}
        });
        web.loadUrl(HOME);
    }
    @Override public void onRequestPermissionsResult(int code,String[] perms,int[] results){super.onRequestPermissionsResult(code,perms,results);if(code==MIC&&mic!=null){if(results.length>0&&results[0]==PackageManager.PERMISSION_GRANTED)mic.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});else mic.deny();mic=null;}}
    @Override protected void onActivityResult(int code,int result,Intent data){super.onActivityResult(code,result,data);if(code==PICK&&picker!=null){
        ValueCallback<Uri[]> callback=picker;picker=null;
        Uri[] uris=null;
        if(result==RESULT_OK&&data!=null){
            android.content.ClipData clip=data.getClipData();
            if(clip!=null&&clip.getItemCount()>0){
                java.util.LinkedHashSet<Uri> selectedUris=new java.util.LinkedHashSet<>();
                for(int i=0;i<clip.getItemCount();i++){
                    Uri uri=clip.getItemAt(i).getUri();
                    if(uri!=null&&"content".equals(uri.getScheme()))selectedUris.add(uri);
                }
                if(!selectedUris.isEmpty())uris=selectedUris.toArray(new Uri[0]);
            }else uris=WebChromeClient.FileChooserParams.parseResult(result,data);
        }
        callback.onReceiveValue(uris);
    }if(code==SAVE){Uri uri=(result==RESULT_OK&&data!=null)?data.getData():null;bridge.complete(uri);}}
    private void result(boolean ok,String message){runOnUiThread(()->{if(web!=null)web.evaluateJavascript("window.donixSaveResult("+ok+","+JSONObject.quote(message)+")",null);});}
    public class ExportBridge {
        @JavascriptInterface public void openArtistLink(String url){
            if(url==null || !java.util.Arrays.asList("https://music.apple.com/jp/artist/poki/1694884736","https://open.spotify.com/artist/39FwSlEAMeSl1xccRqU37n","https://music.apple.com/jp/artist/mochi/1414839803","https://open.spotify.com/artist/73gjp1iYajnD9UqNMbGRVS").contains(url))return;
            runOnUiThread(()->{try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(url)));}catch(Exception e){android.widget.Toast.makeText(MainActivity.this,"リンクを開けませんでした",android.widget.Toast.LENGTH_SHORT).show();}});
        }

        @JavascriptInterface public void searchCharacter(String name){if(name==null||name.trim().isEmpty())return;runOnUiThread(()->{try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse("https://www.google.com/search?tbm=isch&q="+Uri.encode(name+" UTAU キャラクター 公式"))));}catch(Exception e){android.widget.Toast.makeText(MainActivity.this,"ブラウザを開けません",android.widget.Toast.LENGTH_SHORT).show();}});}
        @JavascriptInterface public boolean worldAvailable(){return WORLD_AVAILABLE;}
        @JavascriptInterface public synchronized String worldRender(String data,int length,double pitch,double vib,double clarity){return worldRenderTimed(data,length,pitch,vib,clarity,-1);}
        @JavascriptInterface public synchronized String worldRenderFull(String data,int length,double pitch,double vib,double clarity,double attackMs){return worldRenderTimed(data,length,pitch,vib,clarity,Math.max(0,Math.min(200,attackMs)));}
        private String worldRenderTimed(String data,int length,double pitch,double vib,double clarity,double attackMs){
            if(!WORLD_AVAILABLE)return "ERROR: native engine not loaded";
            if(data==null||data.length()>180000||length<1||length>661500||!Double.isFinite(pitch)||pitch<45||pitch>2200||!Double.isFinite(vib)||!Double.isFinite(clarity))return "ERROR: invalid input (one note max 30 seconds)";
            try{
                byte[] bytes=Base64.decode(data,Base64.DEFAULT);
                if(bytes.length%2!=0||bytes.length<2206||bytes.length>132300)return "ERROR: invalid source length";
                java.nio.ByteBuffer b=java.nio.ByteBuffer.wrap(bytes).order(java.nio.ByteOrder.LITTLE_ENDIAN);
                float[] pcm=new float[bytes.length/2];for(int i=0;i<pcm.length;i++)pcm[i]=b.getShort()/32768f;
                float[] result=nativeWorld(pcm,length,pitch,vib,clarity,attackMs);
                if(result==null||result.length!=length)return "ERROR: invalid output";
                java.nio.ByteBuffer out=java.nio.ByteBuffer.allocate(length*2).order(java.nio.ByteOrder.LITTLE_ENDIAN);
                for(float v:result){if(!Float.isFinite(v))return "ERROR: non-finite output";out.putShort((short)Math.round(Math.max(-1f,Math.min(1f,v))*32767f));}
                return Base64.encodeToString(out.array(),Base64.NO_WRAP);
            }catch(Exception|LinkageError e){return "ERROR: "+String.valueOf(e.getMessage());}
        }

        private File temp;private OutputStream out;private String name,mime;private boolean pending;
        @JavascriptInterface public synchronized boolean begin(String n,String m){if(pending)return false;clear();try{temp=File.createTempFile("donix-",".tmp",getCacheDir());out=new BufferedOutputStream(new FileOutputStream(temp));name=n;mime=m;return true;}catch(Exception e){clear();return false;}}
        @JavascriptInterface public synchronized boolean append(String data){if(out==null)return false;try{out.write(Base64.decode(data,Base64.DEFAULT));return true;}catch(Exception e){clear();return false;}}
        @JavascriptInterface public synchronized boolean finish(){if(out==null||temp==null)return false;try{out.close();out=null;pending=true;}catch(Exception e){clear();return false;}runOnUiThread(()->{try{Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType(mime);i.putExtra(Intent.EXTRA_TITLE,name);startActivityForResult(i,SAVE);}catch(Exception e){clear();result(false,"保存先を開けませんでした。");}});return true;}
        @JavascriptInterface public synchronized void cancel(){if(!pending)clear();}
        synchronized void complete(Uri uri){if(!pending)return;if(uri==null){clear();result(false,"保存を中止しました。");return;}final File source=temp;new Thread(()->{boolean ok=false;try(InputStream in=new FileInputStream(source);OutputStream dest=getContentResolver().openOutputStream(uri,"w")){if(dest==null)throw new IOException("No output");byte[] buf=new byte[65536];int n;while((n=in.read(buf))!=-1)dest.write(buf,0,n);ok=true;}catch(Exception ignored){}finally{clear();result(ok,ok?"保存しました。":"保存に失敗しました。");}}).start();}
        private synchronized void clear(){try{if(out!=null)out.close();}catch(Exception ignored){}out=null;if(temp!=null)temp.delete();temp=null;pending=false;}
    }
    @Override public void onBackPressed(){
        if(web==null){super.onBackPressed();return;}
        web.evaluateJavascript("typeof window.donixBack==='function' && window.donixBack()",handled->{
            if(!"true".equals(handled)&&!isFinishing())super.onBackPressed();
        });
    }
    @Override protected void onDestroy(){if(mic!=null){mic.deny();mic=null;}if(picker!=null){picker.onReceiveValue(null);picker=null;}if(web!=null){web.removeJavascriptInterface("DonixNative");web.destroy();web=null;}super.onDestroy();}
}
