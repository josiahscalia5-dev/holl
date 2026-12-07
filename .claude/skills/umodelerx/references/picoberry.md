# PicoBerry: umx_picoberry_*

Over the CLI the command names are the same. Run `unity command` to see their parameter names.

## umx_picoberry_generate

```text
umx_picoberry_generate — Generate a 3D model with PicoBerry AI and optionally place it in the Unity scene.
Runs inside this Unity Editor and uses the PicoBerry account already signed in there, so no API key is needed.
Unlike the standalone @picoberry/mcp-server, these tools put the result INTO the open Unity scene (mesh and materials baked onto a GameObject, in a single Undo step).
ASYNCHRONOUS. Returns a sessionId right away and does NOT wait. A 3D job usually takes 60-120s.
  Next step: umx_picoberry_wait with that sessionId. Do not call generate again while waiting — each call spends the user's credits.
Image input: imagePath (a local file) or imageAssetId (a PicoBerry image asset).
To match reference images, first run umx_picoberry_generate_image with referenceImagePaths, wait, then pass its sessionId here as imageAssetId.
Placement: give position (and/or rotation, scale, parent) to have the finished model placed automatically.
  Omit them all and the session just finishes; place it later with umx_picoberry_place.
Generation spends credits, so it is OFF until the user enables it at
Edit > Preferences > UModelerX > PicoBerry. The number of concurrent generations is capped there too.
Failure codes: PICOBERRY_MCP_DISABLED, PICOBERRY_MCP_LIMIT, PICOBERRY_NOT_SIGNED_IN, PICOBERRY_PROMPT_REQUIRED, PICOBERRY_IMAGE_NOT_FOUND, PICOBERRY_UNSUPPORTED_IMAGE, PICOBERRY_UNKNOWN_MODEL, PICOBERRY_CATALOG_NOT_READY, PICOBERRY_ASSET_NOT_FOUND, PICOBERRY_NOT_IMAGE, PICOBERRY_NOT_COMPLETE, PICOBERRY_UPLOAD_FAILED, PICOBERRY_NETWORK, PICOBERRY_BAD_VECTOR.
```

## umx_picoberry_status

```text
umx_picoberry_status — Read the current state of PicoBerry generations started over MCP. Returns immediately.
Omit sessionId to list every tracked session.
This does NOT wait. To block until a job finishes use umx_picoberry_wait instead — polling status in a loop wastes turns because the editor only refreshes it every 5 seconds.
Each entry has kind "3d" or "image".
  3D state is one of Input, Uploading, Generating, Complete, Importing, Placed, Failed. Complete means the model is ready but not in the scene yet. Placed means it is in the scene.
  Image state is Generating, Complete or Failed. Complete means call umx_picoberry_import_image; importedPath shows the last import.
Sessions are dropped 48 hours after they finish.
```

## umx_picoberry_wait

```text
umx_picoberry_wait — Block until one PicoBerry generation finishes (or the timeout passes), then return its state.
This is the normal follow-up to umx_picoberry_generate. A 3D job usually takes 60-120s; the default timeout is 180s.
For an image session (from umx_picoberry_generate_image) it returns when the image is ready; then call umx_picoberry_import_image.
For an auto-placing session it returns after the model is actually placed in the scene, with placedObject set to "Name#id".
TIMEOUT IS NOT A FAILURE. timedOut=true means the job is still running server-side, not cancelled. Call umx_picoberry_wait again with the same sessionId. Never re-run umx_picoberry_generate on a timeout — that spends the user's credits a second time.
```

## umx_picoberry_place

```text
umx_picoberry_place — Download a finished PicoBerry asset and place it in the open Unity scene.
Runs inside this Unity Editor and uses the PicoBerry account already signed in there, so no API key is needed.
Unlike the standalone @picoberry/mcp-server, these tools put the result INTO the open Unity scene (mesh and materials baked onto a GameObject, in a single Undo step).
Target it with either sessionId (from umx_picoberry_generate, once it is Complete) or assetId (from umx_picoberry_list, for something generated earlier).
Placing the same asset more than once is fine — call it repeatedly to scatter copies.
position/rotation/scale are local to parent and default to 0,0,0 / 0,0,0 / 1,1,1.
Failure codes: PICOBERRY_TARGET_REQUIRED, PICOBERRY_SESSION_NOT_FOUND, PICOBERRY_ASSET_NOT_FOUND, PICOBERRY_NOT_COMPLETE, PICOBERRY_DOWNLOAD_LIMIT, PICOBERRY_NETWORK, PICOBERRY_NO_MESH, PICOBERRY_PARENT_NOT_FOUND, PICOBERRY_PARENT_AMBIGUOUS, PICOBERRY_BAD_VECTOR.
PICOBERRY_NETWORK is worth one retry: the server-side export is cached, so a second call usually succeeds quickly.
```

## umx_picoberry_list

```text
umx_picoberry_list — List the signed-in user's finished PicoBerry assets: 3D models or images.
category picks which: 3d (default) returns 3D models for umx_picoberry_place; image returns images for umx_picoberry_import_image, or as imageAssetId for umx_picoberry_generate. In-progress jobs are left out.
Feed an assetId from here into umx_picoberry_place to reuse something generated earlier instead of spending credits on a new generation.
hasMore reports whether the server had a full page, so it can be true even when the filter left 0 rows — in that case ask for the next page.
```

## umx_picoberry_generate_image

```text
umx_picoberry_generate_image — Generate a 2D image with PicoBerry AI, optionally guided by up to 4 reference images.
Runs inside this Unity Editor and uses the PicoBerry account already signed in there, so no API key is needed.
Unlike the standalone @picoberry/mcp-server, the result can be imported INTO this Unity project as a texture asset.
Returns after the job is created (a few seconds for upload and job creation) with a sessionId. It does NOT wait for the image.
  Next steps: umx_picoberry_wait with that sessionId, then umx_picoberry_import_image to bring the file into the project.
  Do not call generate_image again while waiting — each call spends the user's credits.
count (1-4) makes that many images of the same prompt in one call. Each image is billed separately and takes
  one concurrent slot. sessionId is still the first image; images lists every sessionId — wait for and import each.
  If credits or the queue run out partway, the call still succeeds with the started images and a stopReason.
referenceImagePaths works best with nano-banana; other models may ignore some or all of them.
To turn the image into a 3D model, pass the sessionId as imageAssetId to umx_picoberry_generate.
Generation spends credits, so it is OFF until the user enables it at
Edit > Preferences > UModelerX > PicoBerry. Image and 3D generations share the concurrent limit set there.
Failure codes: PICOBERRY_MCP_DISABLED, PICOBERRY_MCP_LIMIT, PICOBERRY_PROMPT_REQUIRED, PICOBERRY_IMAGE_NOT_FOUND, PICOBERRY_UNSUPPORTED_IMAGE, PICOBERRY_TOO_MANY_IMAGES, PICOBERRY_BAD_COUNT, PICOBERRY_BAD_RESOLUTION, PICOBERRY_BAD_ASPECT_RATIO, PICOBERRY_BAD_LICENSE, PICOBERRY_NOT_SIGNED_IN, PICOBERRY_CATALOG_NOT_READY, PICOBERRY_UNKNOWN_MODEL, PICOBERRY_LICENSE_LOCKED, PICOBERRY_UPLOAD_FAILED, PICOBERRY_INSUFFICIENT_CREDIT, PICOBERRY_QUEUE_FULL, PICOBERRY_STORAGE_LIMIT, PICOBERRY_NETWORK, PICOBERRY_GENERATION_FAILED.
```

## umx_picoberry_import_image

```text
umx_picoberry_import_image — Download a finished PicoBerry image and import it into this Unity project as a texture asset.
Runs inside this Unity Editor and uses the PicoBerry account already signed in there, so no API key is needed.
Unlike the standalone @picoberry/mcp-server, the result can be imported INTO this Unity project as a texture asset.
Target it with sessionId (from umx_picoberry_generate_image, once umx_picoberry_wait says Complete) or assetId (from umx_picoberry_list with category=image, for an older image).
Each call writes a new file; a name that already exists gets _1, _2 ... instead of being overwritten.
Failure codes: PICOBERRY_TARGET_REQUIRED, PICOBERRY_BAD_FOLDER, PICOBERRY_NOT_SIGNED_IN, PICOBERRY_SESSION_NOT_FOUND, PICOBERRY_ASSET_NOT_FOUND, PICOBERRY_NOT_IMAGE, PICOBERRY_NOT_COMPLETE, PICOBERRY_GENERATION_FAILED, PICOBERRY_NETWORK, PICOBERRY_IMPORT_FAILED.
```
