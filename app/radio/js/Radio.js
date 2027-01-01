// The original renderer only enables the WebGL effect in a standalone page.
// A dynamically inserted classic script still participates in window.load.
if (!window.frameElement) {
	const effect = document.createElement('script');
	effect.src = 'js/Animation07.js';
	document.head.append(effect);
}

class Radio {

	constructor(){
		this.player = new Audio();
		this.playlist = window.radioTracks.map(track => ({
			...track,
			src: 'radio-file/' + encodeURIComponent(track.file) +
				(location.protocol === 'file:' ? '' : '?v=' + track.version)
		}));
		this.player.preload = 'none';
		if (location.protocol !== 'file:') this.player.crossOrigin = 'anonymous';
		this.player.src = this.playlist[0].src;
		this.canPlay = false;
	}
	
	init(){
		this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
		this.analyser = this.audioContext.createAnalyser();
		this.analyser.fftSize = 1024;
		this.bufferLength = this.analyser.frequencyBinCount;
		this.data = new Uint8Array(this.bufferLength);
		this.analyser.getByteTimeDomainData(this.data);
		this.source = this.audioContext.createMediaElementSource( this.player );
		this.source.connect( this.analyser );
		this.source.connect( this.audioContext.destination );
	}
	
	togglePlay(){
		if(!this.canPlay){
			this.init();
			this.canPlay = true;
		}
		if( this.player.paused ){
			Promise.all([this.audioContext.resume(), this.player.play()]).catch(error => {
				if (error.name !== 'AbortError') this.player.dispatchEvent(new Event('error'));
			});
		}else{
			this.player.pause();
		}
	}
	
	update(){
		this.bufferLength = this.analyser.frequencyBinCount;
		this.data = new Uint8Array(this.bufferLength);
		this.analyser.getByteTimeDomainData(this.data);
	}

}