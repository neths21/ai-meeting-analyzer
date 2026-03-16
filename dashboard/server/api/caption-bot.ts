import { Router } from 'express';
import { spawn } from 'child_process';
import path from 'path';
import fs from 'fs';
import { WebSocketServer, WebSocket } from 'ws';
import { fileURLToPath } from 'url';

const router = Router();

// Get the current file's directory
const currentFilePath = fileURLToPath(import.meta.url);
const currentDir = path.dirname(currentFilePath);
const projectRoot = path.resolve(currentDir, '../../..');

let captionBotProcess: any = null;
let vttFilePath: string | null = null;
let wss: WebSocketServer | null = null;

// Function to broadcast caption data to all connected clients
function broadcastCaption(caption: any) {
  if (wss) {
    wss.clients.forEach((client: WebSocket) => {
      if (client.readyState === WebSocket.OPEN) {
        client.send(JSON.stringify({
          type: 'caption',
          data: caption,
          timestamp: new Date().toISOString()
        }));
      }
    });
  }
}

// Set WebSocket server instance
export function setWebSocketServer(server: WebSocketServer) {
  wss = server;
}

router.post('/start', async (req: any, res: any) => {
  try {
    const { meetLink } = req.body;

    if (!meetLink) {
      return res.status(400).json({ error: 'Meet link is required' });
    }

    if (captionBotProcess) {
      return res.status(400).json({ error: 'Caption bot is already running' });
    }

    const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
    vttFilePath = path.join(projectRoot, 'meeting-bot', `captions_${timestamp}.vtt`);

    const pythonExecutable = 'python'; // Use your preferred Python command here
    const scriptPath = path.join(projectRoot, 'meeting-bot', 'caption_bot.py');
    console.log(`Script path: ${scriptPath}`);

    if (!fs.existsSync(scriptPath)) {
      console.error(`Script not found at path: ${scriptPath}`);
      return res.status(500).json({ error: 'Caption bot script not found' });
    }

    console.log('Starting Python process...');
    console.log('Meet Link:', meetLink);

    const env = {
      ...process.env,
      MEET_LINK: meetLink,
      PYTHONUNBUFFERED: '1',
      PYTHONPATH: path.join(projectRoot, 'meeting-bot'),
    };

    captionBotProcess = spawn(pythonExecutable, [scriptPath], {
      env,
      stdio: ['pipe', 'pipe', 'pipe'],
      cwd: path.join(projectRoot, 'meeting-bot'),
    });

    captionBotProcess.stdout.on('data', (data: Buffer) => {
      const output = data.toString().trim();
      console.log(`Caption Bot Output: ${output}`);
      try {
        const jsonData = JSON.parse(output);
        console.log('Parsed JSON data:', jsonData);
        // Broadcast the caption data to all connected clients
        broadcastCaption(jsonData);
      } catch (err) {
        console.log('Non-JSON Output:', output); // Logging non-JSON responses
      }
    });

    captionBotProcess.stderr.on('data', (data: Buffer) => {
      const error = data.toString().trim();
      console.error(`Caption Bot Error: ${error}`);
    });

    captionBotProcess.on('error', (error: Error) => {
      console.error('Failed to start caption bot process:', error);
      captionBotProcess = null;
      res.status(500).json({ 
        error: 'Failed to start caption bot process',
        details: error.message
      });
    });

    captionBotProcess.on('close', (code: number) => {
      console.log(`Caption Bot process exited with code ${code}`);
      captionBotProcess = null;
    });

    setTimeout(() => {
      if (captionBotProcess) {
        res.json({ message: 'Caption bot started successfully' });
      } else {
        res.status(500).json({ error: 'Caption bot failed to start' });
      }
    }, 1000);

  } catch (error) {
    console.error('Error starting caption bot:', error);
    res.status(500).json({ 
      error: 'Failed to start caption bot',
      details: error instanceof Error ? error.message : String(error)
    });
  }
});

router.post('/stop', async (req: any, res: any) => {
  try {
    if (!captionBotProcess) {
      return res.status(400).json({ error: 'Caption bot is not running' });
    }

    // Gracefully killing the process
    captionBotProcess.kill('SIGTERM');
    captionBotProcess = null;

    res.json({ message: 'Caption bot stopped successfully' });
  } catch (error) {
    console.error('Error stopping caption bot:', error);
    res.status(500).json({ error: 'Failed to stop caption bot' });
  }
});

router.get('/download', (req: any, res: any) => {
  try {
    if (!vttFilePath || !fs.existsSync(vttFilePath)) {
      return res.status(404).json({ error: 'No VTT file available' });
    }

    res.setHeader('Content-Type', 'text/vtt');
    res.setHeader('Content-Disposition', `attachment; filename=${path.basename(vttFilePath)}`);

    const fileStream = fs.createReadStream(vttFilePath);
    fileStream.pipe(res);
  } catch (error) {
    console.error('Error downloading VTT file:', error);
    res.status(500).json({ error: 'Failed to download VTT file' });
  }
});

export default router;
