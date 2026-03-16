import React, { useState, useEffect } from 'react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { useToast } from '@/hooks/use-toast';

interface CaptionBotProps {
  onCaptionsReceived: (captions: { speaker: string; text: string }[]) => void;
  isConnected: boolean;
  onConnect: () => void;
  onDisconnect: () => void;
}

export function CaptionBot({ 
  onCaptionsReceived, 
  isConnected,
  onConnect,
  onDisconnect 
}: CaptionBotProps) {
  const [meetLink, setMeetLink] = useState('');
  const [isRunning, setIsRunning] = useState(false);
  const { toast } = useToast();

  // Update running state based on connection
  useEffect(() => {
    setIsRunning(isConnected);
  }, [isConnected]);

  const startCaptionBot = async () => {
    if (!meetLink) {
      toast({
        title: "Error",
        description: "Please enter a Google Meet link",
        variant: "destructive"
      });
      return;
    }

    try {
      // Call the backend API to start the caption bot
      const response = await fetch('/api/caption-bot/start', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ meetLink }),
      });

      if (!response.ok) {
        throw new Error('Failed to start caption bot');
      }

      onConnect();
      toast({
        title: "Success",
        description: "Caption bot started successfully",
      });
    } catch (error) {
      toast({
        title: "Error",
        description: "Failed to start caption bot",
        variant: "destructive"
      });
    }
  };

  const stopCaptionBot = async () => {
    try {
      const response = await fetch('/api/caption-bot/stop', {
        method: 'POST',
      });

      if (!response.ok) {
        throw new Error('Failed to stop caption bot');
      }

      onDisconnect();
      toast({
        title: "Success",
        description: "Caption bot stopped successfully",
      });
    } catch (error) {
      toast({
        title: "Error",
        description: "Failed to stop caption bot",
        variant: "destructive"
      });
    }
  };

  const downloadVtt = async () => {
    try {
      const response = await fetch('/api/caption-bot/download');
      
      if (!response.ok) {
        throw new Error('Failed to download VTT file');
      }

      // Get the filename from the Content-Disposition header
      const contentDisposition = response.headers.get('Content-Disposition');
      const filename = contentDisposition
        ? contentDisposition.split('filename=')[1].replace(/"/g, '')
        : 'captions.vtt';

      // Create a blob from the response
      const blob = await response.blob();
      
      // Create a download link
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      
      // Clean up
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      toast({
        title: "Success",
        description: "VTT file downloaded successfully",
      });
    } catch (error) {
      toast({
        title: "Error",
        description: "Failed to download VTT file",
        variant: "destructive"
      });
    }
  };

  return (
    <div className="bg-white rounded-lg shadow p-4">
      <h3 className="text-lg font-semibold mb-4">Caption Bot</h3>
      <div className="space-y-4">
        <div className="flex space-x-2">
          <Input
            type="text"
            placeholder="Enter Google Meet link"
            value={meetLink}
            onChange={(e) => setMeetLink(e.target.value)}
            disabled={isRunning}
          />
          {!isRunning ? (
            <Button onClick={startCaptionBot}>
              Start Bot
            </Button>
          ) : (
            <Button variant="destructive" onClick={stopCaptionBot}>
              Stop Bot
            </Button>
          )}
        </div>
        <div className="flex justify-between items-center">
          <p className="text-sm text-gray-500">
            {isRunning 
              ? "Bot is running and capturing captions..."
              : "Enter a Google Meet link to start capturing captions"}
          </p>
          {!isRunning && (
            <Button 
              variant="outline" 
              size="sm" 
              onClick={downloadVtt}
              className="flex items-center"
            >
              <span className="material-icons text-sm mr-1">download</span>
              Download VTT
            </Button>
          )}
        </div>
      </div>
    </div>
  );
} 