let canvas, c, canvasgl, gl, radio, animation, w, h, w2, h2, txt, pos, ini, fin, iAnim, u, listAnimations, lastAnim, lastCtx, time, pause;

function init(){

	iAnim = 0;
	const stage = document.getElementById('stage');
	document.querySelector('footer').hidden = false;
	radio = new Radio();

	canvas = document.createElement('canvas');
	canvasgl = document.createElement('canvas');
	canvasgl.style.display = 'none';
	stage.append(canvas, canvasgl);
	c = canvas.getContext('2d');
	// Embedded Radio uses only the 2D effects. Avoid creating a GPU context there.
	if (!window.frameElement) {
		gl = canvasgl.getContext('webgl') || canvasgl.getContext('experimental-webgl');
	}
	resizeVisual(stage);
	new ResizeObserver(() => resizeVisual(stage)).observe(stage);

	listAnimations = [
		{index: 0, anim: Animation01},
		{index: 1, anim: Animation02},
		{index: 2, anim: Animation03},
		{index: 3, anim: Animation05},
		{index: 4, anim: Animation06}
	];
	
	if (gl && typeof Animation07 !== "undefined") {
		/* I got the permission from BigWIngs(shadertoy.com/user/BigWIngs) on 2019-03-14 as seen here https://www.shadertoy.com/view/MdfBRX */
		listAnimations.push( {index: 5, anim: Animation07 } );
	}
	
	createUI();
	addEvents();
	showPicker();
}

function createUI(){
	pause = document.createElement('div');
	pause.id = 'pause';
	let select = document.createElement('select');
	select.id = 'playlist';
	let slug = getParameter();
	for(let i = 0; i < radio.playlist.length; i++){
		let opt = document.createElement('option');
		opt.value = i;
		opt.innerText = radio.playlist[i].name;
		if( radio.playlist[i].slug === slug){
			opt.selected = true;
			radio.player.src = radio.playlist[i].src;
		}
		select.appendChild( opt );
	}
	let btn = document.createElement('button');
	btn.id = 'btnPlay';
	btn.innerText = "Play";
	btn.addEventListener('click', (e)=>{ togglePlay(e) } );
	pause.appendChild( select );
	pause.appendChild( btn );
	document.getElementById('stage').appendChild(pause);
}

function selectAnimation(){
	time = (Math.random() * 7000) + 7000;
	let currentAnimation = listAnimations[Math.floor(Math.random()*listAnimations.length)];
	if( lastAnim !== currentAnimation.index){
		lastAnim = currentAnimation.index;
		let anim = new currentAnimation.anim();
		if( lastCtx !== anim.context ){
			changeCanvas( anim.context );
			lastCtx = anim.context;
		}
		animation = anim;
	}
}

function changeCanvas(ctx){
	const stage = canvas.parentElement;
	if (stage.classList.contains('frozen')) {
		stage.classList.remove('frozen');
		// Exclude time spent paused from the effect timer.
		if (ini && fin) ini += Date.now() - fin;
		resizeVisual(stage);
	}
	switch(ctx){
		case 'pause' :
				pause.style.display = 'flex';
				canvas.style.display = 'none';
				canvasgl.style.display = 'none';
			break;
		case '2d' :
				pause.style.display = 'none';
				canvas.style.display = 'block';
				canvasgl.style.display = 'none';
			break;
		case 'webgl' :
				pause.style.display = 'none';
				canvasgl.style.display = 'block';
				canvas.style.display = 'none';
				c.clearRect(0,0,w,h);
			break;
	}
}

function showPicker(){
	cancelAnimationFrame(u);
	changeCanvas('pause');
}

// Keep the last painted frame during a seek, a track handoff or a pause.
// A source change resets currentTime, so it cannot identify a user reset.
function holdVisual(){
	cancelAnimationFrame(u);
	pause.style.display = 'none';
	if (animation) canvas.parentElement.classList.add('frozen');
}

function resumeVisual(){
	if (radio.player.paused || radio.player.readyState < 3) return;
	cancelAnimationFrame(u);
	if (!animation) selectAnimation();
	changeCanvas(animation.context);
	update();
}

function update(t = performance.now()){

	if( radio.player.paused ){
		holdVisual();
		return;
	}
		
	u = requestAnimationFrame(update);

	radio.analyser.getByteTimeDomainData(radio.data);


	animation.show(t);

	if(!ini)
		ini = Date.now();
	fin = Date.now();
	
	
	if( fin - ini > time ){
		iAnim = (iAnim + 1) % listAnimations.length;
		selectAnimation();
		ini = null;
	}	

}

function togglePlay(e){
	e.preventDefault();
	radio.togglePlay();
	if (radio.player.paused) {
		if (radio.player.currentTime > 0) holdVisual();
		else showPicker();
	}
}

// CSS owns the space left by the controls. Resize the drawing buffers only
// when that space changes, without restarting playback or its frame loop.
function resizeVisual(stage) {
	// A resize clears the backing store. Fit the retained image with CSS
	// and resize the buffers when playback resumes.
	if (stage.classList.contains('frozen')) return;
	const width = stage.clientWidth;
	const height = stage.clientHeight;
	if (!width || !height) return;
	// At most 256 audio samples draw bars at a pitch of 10 pixels.
	// Bound the backing store on 4K monitors without stretching either axis.
	const density = Math.min(1, 2560 / width, 1440 / height);
	const pixelsX = Math.max(1, Math.round(width * density));
	const pixelsY = Math.max(1, Math.round(height * density));
	if (w && pixelsX === canvas.width && pixelsY === canvas.height) return;
	canvas.width = pixelsX;
	canvas.height = pixelsY;
	// The circular effects use fixed sample radii. Fit short landscape views
	// by applying the same factor on both axes.
	const scale = Math.min(1, pixelsX / 320, pixelsY / 340);
	c.setTransform(scale, 0, 0, scale, 0, 0);
	w = pixelsX / scale;
	h = pixelsY / scale;
	w2 = w >> 1;
	h2 = h >> 1;
	if (animation instanceof Animation01) animation.sliceWidth = w / radio.bufferLength;
	// Particles keep the previous center in their radial gradient.
	if (animation instanceof Animation03) animation = new Animation03();

	if (!gl) return;
	// Limit the pixel cost of the rain shader, retaining the stage aspect.
	const ratio = Math.min(1, 1280 / pixelsX, 720 / pixelsY);
	canvasgl.width = Math.max(1, Math.round(pixelsX * ratio));
	canvasgl.height = Math.max(1, Math.round(pixelsY * ratio));
	if (animation?.context === 'webgl') {
		const {program, uniformLocations} = animation.programInfo;
		gl.useProgram(program);
		gl.viewport(0, 0, gl.drawingBufferWidth, gl.drawingBufferHeight);
		gl.uniform3f(uniformLocations.resolution, gl.drawingBufferWidth, gl.drawingBufferHeight, 0);
	}
}

function addEvents(){
	radio.player.addEventListener('playing', resumeVisual);
	// Use the same pending-play cancellation path as the toolbar.
	const toggle = () => document.getElementById('toggle').click();
	canvas.addEventListener('click', toggle);
	canvasgl.addEventListener('click', toggle);
}

function getParameter() {
	let url = window.location.pathname;
	return url.replace(/\/radio\//,'').replace(/[\W_]+/g,'');
}

window.onload = ()=>{	init(); };
