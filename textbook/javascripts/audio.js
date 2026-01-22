// Inline audio player for MP3 links
// Prevents navigation and plays audio in-place

document.addEventListener('DOMContentLoaded', function() {
  let currentAudio = null;
  let currentLink = null;
  
  // Find all links to .mp3 files
  document.querySelectorAll('a[href$=".mp3"]').forEach(function(link) {
    // Store original text
    const originalText = link.textContent;
    
    link.addEventListener('click', function(e) {
      e.preventDefault(); // Stop navigation!
      
      const audioUrl = link.href;
      
      // If clicking the same link that's playing, toggle pause/play
      if (currentAudio && currentLink === link) {
        if (currentAudio.paused) {
          currentAudio.play();
          link.textContent = '⏸';
        } else {
          currentAudio.pause();
          link.textContent = '▶';
        }
        return;
      }
      
      // Stop any currently playing audio and reset its icon
      if (currentAudio) {
        currentAudio.pause();
        if (currentLink) {
          currentLink.textContent = '▶';
        }
      }
      
      // Create and play new audio
      currentAudio = new Audio(audioUrl);
      currentLink = link;
      
      currentAudio.play().catch(function(err) {
        console.error('Audio playback failed:', err);
        link.textContent = '❌';
        setTimeout(function() {
          link.textContent = originalText;
        }, 2000);
      });
      
      // Visual feedback - show pause icon while playing
      link.textContent = '⏸';
      
      // Reset icon when audio ends
      currentAudio.onended = function() {
        link.textContent = '▶';
        currentAudio = null;
        currentLink = null;
      };
    });
    
    // Add cursor pointer and title for better UX
    link.style.cursor = 'pointer';
    link.title = 'Click to play audio';
  });
});
